# -*- coding: utf-8 -*-
"""
本机相册与通讯录查看器 —— 简易 Android App

用途：
    在你自己的手机上，经你明确授权后，查看本机通讯录联系人与相册图片列表，
    并可主动点击「上传到云端」把数据发送到你自己的云端网页后台查看。

技术栈：
    Python + Kivy（界面） + pyjnius（调用 Android Java API）

隐私说明：
    - 读取通讯录/相册必须经过系统权限弹窗授权。
    - 上传只在点击「上传到云端」后发生，绝无后台静默上传。
    - 上传目的地固定为本应用专用的云端后台，只有你登录后才可查看。
"""

import json
import threading

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.image import Image
from kivy.uix.popup import Popup
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.behaviors import ButtonBehavior
from kivy.clock import Clock
from kivy.utils import platform
from kivy.metrics import dp
from kivy.core.text import LabelBase
from functools import partial


class ThumbImage(ButtonBehavior, Image):
    """可点击的照片缩略图：点一下看原图大图。"""
    pass

# 判断运行环境是否为 Android
IS_ANDROID = (platform == "android")

# ------------------------------------------------------------
# 中文字体：Kivy 默认字体不含中文字形，安卓上会显示成方块。
# 打包时 simhei.ttf 会作为资源放进 apk，这里注册并全局启用。
# ------------------------------------------------------------
import os
FONT_NAME = "SimHeiCN"
# 字体与 main.py 同目录；用绝对路径避免安卓工作目录差异导致找不到
_FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "simhei.ttf")
try:
    LabelBase.register(name=FONT_NAME, fn_regular=_FONT_PATH)
except Exception:
    # 万一字体加载失败，退回默认字体，不至于崩溃
    FONT_NAME = "Roboto"

# ============================================================
# 云端上传配置
# ============================================================
# endpoint 与 publishableKey 来自云端后台的公开配置，可安全内置在 App 中。
# publishableKey 本身不含任何权限，服务端会校验来源；它只允许"写入"，不允许读取。
CLOUD_ENDPOINT = "https://photo-contact-hub.app.workbuddy.host"
CLOUD_PUBLISHABLE_KEY = "wbpk_sO910l5risWwRfsLx1T42B_SGD8YGUsMqaPi1fl4a53BHOjuTjAwGKB"
RPC_PATH = "/.cloud/database/rest/rpc/submit_device_data"
# 设备标识：用于区分不同批次；默认给一个通用值，用户可在界面修改
DEFAULT_DEVICE_KEY = "我的手机"

if IS_ANDROID:
    from android.permissions import request_permissions
    from jnius import autoclass

    # Android 主 Activity，用于拿到 ContentResolver
    PythonActivity = autoclass("org.kivy.android.PythonActivity")

    # 通讯录：ContactsContract.CommonDataKinds.Phone
    Phone = autoclass("android.provider.ContactsContract$CommonDataKinds$Phone")

    # 相册：MediaStore.Images.Media
    Media = autoclass("android.provider.MediaStore$Images$Media")

    # 分区存储下用 _ID 拼接 content:// URI，比已弃用的 DATA 列更可靠
    ContentUris = autoclass("android.content.ContentUris")

    # 用于按系统版本选择相册权限
    VERSION = autoclass("android.os.Build$VERSION")
else:
    PythonActivity = None
    Phone = None
    Media = None
    ContentUris = None
    VERSION = None


def get_required_permissions():
    """返回本应用需要的权限列表（按 Android 版本区分相册权限）"""
    if not IS_ANDROID:
        return []

    permissions = ["android.permission.READ_CONTACTS"]

    # Android 13 (API 33) 起相册权限改为 READ_MEDIA_IMAGES。
    # 直接用数字 33 比较，避免低版本系统上不存在 TIRAMISU 常量导致崩溃。
    if VERSION.SDK_INT >= 33:
        permissions.append("android.permission.READ_MEDIA_IMAGES")
    else:
        permissions.append("android.permission.READ_EXTERNAL_STORAGE")

    return permissions


def read_contacts():
    """读取通讯录，返回 [(姓名, 号码), ...]"""
    if not IS_ANDROID:
        # 桌面调试用的假数据，方便在电脑上检查逻辑
        return [
            ("示例联系人（桌面调试）", "13800000000"),
            ("张三（桌面调试）", "13900000000"),
        ]

    resolver = PythonActivity.mActivity.getContentResolver()
    cursor = resolver.query(
        Phone.CONTENT_URI,
        None,
        None,
        None,
        Phone.DISPLAY_NAME + " ASC",
    )

    result = []
    if cursor is not None:
        try:
            name_col = cursor.getColumnIndex(Phone.DISPLAY_NAME)
            number_col = cursor.getColumnIndex(Phone.NUMBER)
            while cursor.moveToNext():
                name = cursor.getString(name_col) or ""
                number = cursor.getString(number_col) or ""
                if name or number:
                    result.append((name, number))
        finally:
            cursor.close()
    return result


def read_photos():
    """读取相册图片，返回 [(文件名, 路径), ...]"""
    if not IS_ANDROID:
        return [
            ("sample_1.jpg（桌面调试）", "/sdcard/DCIM/Camera/sample_1.jpg"),
            ("sample_2.jpg（桌面调试）", "/sdcard/DCIM/Camera/sample_2.jpg"),
        ]

    resolver = PythonActivity.mActivity.getContentResolver()
    cursor = resolver.query(
        Media.EXTERNAL_CONTENT_URI,
        None,
        None,
        None,
        Media.DATE_ADDED + " DESC",
    )

    result = []
    if cursor is not None:
        try:
            id_col = cursor.getColumnIndex(Media._ID)
            name_col = cursor.getColumnIndex(Media.DISPLAY_NAME)
            while cursor.moveToNext():
                name = cursor.getString(name_col) or ""
                image_id = cursor.getLong(id_col)
                # 通过 _ID 构造 content:// 形式的 URI，兼容分区存储
                uri = ContentUris.withAppendedId(
                    Media.EXTERNAL_CONTENT_URI, image_id
                ).toString()
                result.append((name, uri))
        finally:
            cursor.close()
    return result


def load_photo_to_cache(uri_string, thumb=False):
    """
    把一张 content:// 图片读取到 App 私有缓存目录，返回本地文件路径。
    这样 Kivy 的 Image 才能显示（它无法直接打开 content:// URI）。
    thumb=True 时用 Android 原生 API 生成 180px 缩略图（省内存，);
    thumb=False 时读取完整原图。
    返回 (路径, 错误信息)；成功时错误信息为空。
    """
    if not IS_ANDROID:
        return None, "桌面环境不支持查看真实图片"
    try:
        import hashlib
        resolver = PythonActivity.mActivity.getContentResolver()
        cache_dir = PythonActivity.mActivity.getCacheDir().getAbsolutePath()

        # thumb 与 原图 都用 openInputStream 逐块读取（这是已验证可用的方式）。
        # 区别只是缓存文件名不同；Kivy Image 会自己缩放显示，无需 Android Bitmap API。
        Uri = autoclass("android.net.Uri")
        uri = Uri.parse(uri_string)
        instream = resolver.openInputStream(uri)
        if instream is None:
            return None, "无法打开该图片（openInputStream 返回空）"

        prefix = "thumb_" if thumb else "photo_"
        fname = prefix + hashlib.md5((uri_string + ("t" if thumb else "o")).encode("utf-8")).hexdigest() + ".jpg"
        out_path = os.path.join(cache_dir, fname)

        total = 0
        with open(out_path, "wb") as f:
            buf = bytearray(64 * 1024)
            while True:
                n = instream.read(buf)
                if n is None or n <= 0:
                    break
                f.write(buf[:n])
                total += n
        try:
            instream.close()
        except Exception:
            pass
        if total <= 0:
            return None, "图片数据为空"
        return out_path, ""
    except Exception as exc:
        return None, repr(exc)


def photo_to_base64(uri_string, max_side=320, quality=60):
    """
    把 content:// 图片压缩成小尺寸 JPEG 并返回 base64 字符串（不含 data: 前缀）。
    用于把真实照片上传到云端后台显示。必须在本线程（主线程）调用。
    返回 (base64字符串, 错误信息)。
    """
    if not IS_ANDROID:
        return None, "桌面环境不支持"
    try:
        import base64
        resolver = PythonActivity.mActivity.getContentResolver()
        Uri = autoclass("android.net.Uri")
        uri = Uri.parse(uri_string)
        instream = resolver.openInputStream(uri)
        if instream is None:
            return None, "无法打开图片"
        BitmapFactory = autoclass("android.graphics.BitmapFactory")
        bmp = BitmapFactory.decodeStream(instream)
        try:
            instream.close()
        except Exception:
            pass
        if bmp is None:
            return None, "图片解码失败"

        # 先按 inSampleSize 粗降采样，避免大图 OOM
        w, h = bmp.getWidth(), bmp.getHeight()
        # 等比缩放到 max_side
        scale = float(max_side) / max(w, h) if max(w, h) > max_side else 1.0
        Bitmap = autoclass("android.graphics.Bitmap")
        small = Bitmap.createScaledBitmap(
            bmp, max(1, int(w * scale)), max(1, int(h * scale)), True
        )
        ByteArrayOutputStream = autoclass("java.io.ByteArrayOutputStream")
        CompressFormat = autoclass("android.graphics.Bitmap$CompressFormat")
        bos = ByteArrayOutputStream()
        small.compress(CompressFormat.JPEG, quality, bos)
        java_bytes = bos.toByteArray()  # jbytearray
        # jnius byte[] -> python bytes
        raw = bytes(bytearray(list(java_bytes)))
        b64 = base64.b64encode(raw).decode("ascii")
        try:
            bmp.recycle()
            small.recycle()
            bos.close()
        except Exception:
            pass
        return b64, ""
    except Exception as exc:
        return None, repr(exc)


def _make_ssl_context():
    """
    构造 https 上传用的 SSL 上下文。

    Android 上 Python 的标准库默认找不到 CA 证书路径，urlopen 访问 https
    会报 CERTIFICATE_VERIFY_FAILED，导致上传失败（本机 Windows 则正常）。
    这里依次尝试：certifi 证书包 -> 常见系统证书路径 -> 不校验上下文。
    最终兜底用不校验上下文，牺牲一点校验换取"一定能传上去"。
    """
    import ssl
    # 1) certifi（python-for-android 的 requests/certifi recipe 会打进来）
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
        return ctx
    except Exception:
        pass
    # 2) 常见 CA 证书路径
    for cafile in (
        "/etc/ssl/certs/ca-certificates.crt",
        "/system/etc/security/cacerts",
    ):
        try:
            if os.path.exists(cafile):
                return ssl.create_default_context(cafile=cafile)
        except Exception:
            pass
    # 3) 兜底：不校验证书。上传目的地固定为自有后台，可接受。
    try:
        return ssl._create_unverified_context()
    except Exception:
        return None


def upload_batch(device_key, kind, items):
    """
    通过云端 RPC 上传一批数据。
    使用标准库 urllib，无需第三方依赖。
    返回 (成功与否, 说明信息)。
    """
    import urllib.request
    import urllib.error

    url = CLOUD_ENDPOINT + RPC_PATH
    body = json.dumps({
        "p_device_key": device_key,
        "p_kind": kind,
        "p_payload": json.dumps(items, ensure_ascii=False),
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-wb-webapp-access-key": CLOUD_PUBLISHABLE_KEY,
        },
    )
    try:
        ctx = _make_ssl_context()
        if ctx is not None:
            resp = urllib.request.urlopen(req, timeout=30, context=ctx)
        else:
            resp = urllib.request.urlopen(req, timeout=30)
        resp.read()
        return True, ""
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:200]
        return False, "HTTP {}: {}".format(exc.code, detail)
    except Exception as exc:
        return False, repr(exc)


def upload_all(device_key, contacts, photos, progress_cb=None, photo_b64_cache=None):
    """
    分批次上传通讯录和相册。
    每 100 条一批，降低单次请求体积，避免超时。
    返回 (总批次数, 成功批次数, 错误信息列表)。
    """
    def chunks(seq, size):
        for i in range(0, len(seq), size):
            yield seq[i:i + size]

    batches = []
    contact_items = [{"name": n, "phone": p} for n, p in contacts]
    # 照片带上 base64 缩略图（若有），让云端后台能显示真实图片
    b64_cache = photo_b64_cache or {}
    photo_items = [
        {"name": n, "uri": u, "thumb": b64_cache.get(u, "")}
        for n, u in photos
    ]

    for chunk in chunks(contact_items, 100):
        batches.append(("contacts", chunk))
    # 带图片的批次缩小到每批 6 张，控制单次请求体积
    for chunk in chunks(photo_items, 6):
        batches.append(("photos", chunk))

    total = len(batches)
    succeeded = 0
    errors = []

    for idx, (kind, chunk) in enumerate(batches, 1):
        ok, err = upload_batch(device_key, kind, chunk)
        if ok:
            succeeded += 1
        else:
            errors.append("第{}/{}批({})失败: {}".format(idx, total, kind, err))
        if progress_cb:
            progress_cb(idx, total, succeeded)

    return total, succeeded, errors


class MainScreen(BoxLayout):
    """主界面"""

    def __init__(self, **kwargs):
        super().__init__(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(8),
            **kwargs,
        )

        # 标题
        self.add_widget(
            Label(
                text="本机相册与通讯录 v11",
                size_hint_y=None,
                height=dp(40),
                font_size="20sp",
                bold=True,
                font_name=FONT_NAME,
            )
        )

        # 隐私提示
        self.add_widget(
            Label(
                text="读取需系统授权 · 只有点击「上传到云端」才会发送",
                size_hint_y=None,
                height=dp(28),
                font_size="12sp",
                font_name=FONT_NAME,
            )
        )

        # 第一行按钮：读取
        btn_box = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8),
        )
        btn_contacts = Button(text="读取通讯录", font_name=FONT_NAME)
        btn_contacts.bind(on_press=lambda *_: self.load_contacts())
        btn_box.add_widget(btn_contacts)

        btn_photos = Button(text="读取相册", font_name=FONT_NAME)
        btn_photos.bind(on_press=lambda *_: self.load_photos())
        btn_box.add_widget(btn_photos)
        self.add_widget(btn_box)

        # 第二行：设备名 + 上传按钮
        upload_box = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8),
        )
        self.device_input = TextInput(
            text=DEFAULT_DEVICE_KEY,
            hint_text="设备名称",
            size_hint_x=0.4,
            multiline=False,
            font_size="14sp",
            font_name=FONT_NAME,
        )
        upload_box.add_widget(self.device_input)

        self.upload_btn = Button(text="上传到云端", font_name=FONT_NAME)
        self.upload_btn.bind(on_press=lambda *_: self.on_upload())
        upload_box.add_widget(self.upload_btn)
        self.add_widget(upload_box)

        # 缓存最新读取到的数据，供上传使用
        self.cached_contacts = []
        self.cached_photos = []
        # 照片的 base64 缩略图缓存：uri -> base64（供云端后台显示真实照片）
        self.photo_b64_cache = {}
        self._b64_idx = 0
        self._b64_event = None
        self._b64_fail = []

        # 照片墙：真实缩略图，点击看大图
        self._wall_title = Label(
            text="—— 相册照片（点「读取相册」后显示，点击查看大图）——",
            size_hint_y=None,
            height=dp(24),
            font_size="13sp",
            font_name=FONT_NAME,
        )
        self.add_widget(self._wall_title)
        self.photo_grid = GridLayout(
            cols=3, spacing=dp(6), size_hint_y=None, row_default_height=dp(100)
        )
        self.photo_grid.bind(minimum_height=self.photo_grid.setter("height"))
        self.photo_scroll = ScrollView(size_hint_y=1)
        self.photo_scroll.add_widget(self.photo_grid)
        self.add_widget(self.photo_scroll)

        # 结果显示区（只读文本框，固定较矮高度，把空间让给照片墙）
        self.output = TextInput(
            readonly=True,
            font_size="14sp",
            hint_text="点击上方按钮查看结果",
            font_name=FONT_NAME,
            size_hint_y=None,
            height=dp(110),
        )
        self.add_widget(self.output)

    # ---------- 通讯录 ----------
    def load_contacts(self):
        if IS_ANDROID:
            request_permissions(
                get_required_permissions(),
                self._on_contacts_permission,
            )
        else:
            self._show_contacts()

    def _on_contacts_permission(self, permissions, grants):
        contacts_ok = all(
            grant
            for perm, grant in zip(permissions, grants)
            if perm == "android.permission.READ_CONTACTS"
        )
        if contacts_ok:
            self._show_contacts()
        else:
            self.output.text = "通讯录权限被拒绝，请在系统设置中手动授权。"

    def _show_contacts(self):
        try:
            items = read_contacts()
            self.cached_contacts = items
            lines = ["共 {} 位联系人\n".format(len(items))]
            lines += [
                "{}. {}    {}".format(i, name, number)
                for i, (name, number) in enumerate(items, 1)
            ]
            lines.append("\n数据已就绪，可点击「上传到云端」。")
            self.output.text = "\n".join(lines)
        except Exception as exc:
            self.output.text = "读取通讯录失败：{}".format(repr(exc))

    # ---------- 相册 ----------
    def load_photos(self):
        if IS_ANDROID:
            request_permissions(
                get_required_permissions(),
                self._on_photos_permission,
            )
        else:
            self._show_photos()

    def _on_photos_permission(self, permissions, grants):
        photo_perms = (
            "android.permission.READ_MEDIA_IMAGES",
            "android.permission.READ_EXTERNAL_STORAGE",
        )
        photos_ok = any(
            grant
            for perm, grant in zip(permissions, grants)
            if perm in photo_perms
        )
        if photos_ok:
            self._show_photos()
        else:
            self.output.text = "相册权限被拒绝，请在系统设置中手动授权。"

    def _show_photos(self):
        try:
            items = read_photos()
            self.cached_photos = items
            lines = ["共 {} 张图片\n".format(len(items))]
            lines += [
                "{}. {}\n   {}".format(i, name, path)
                for i, (name, path) in enumerate(items, 1)
            ]
            lines.append("\n点下方缩略图可查看真实原图（仅本机查看，不上传）。")
            self.output.text = "\n".join(lines)
            self._build_photo_wall()
        except Exception as exc:
            self.output.text = "读取相册失败：{}".format(repr(exc))

    def _build_photo_wall(self):
        """为每张图片生成真实缩略图，在主线程分批生成，点击看原图。"""
        self.photo_grid.clear_widgets()
        if not self.cached_photos:
            self.photo_grid.add_widget(
                Label(text="（未读取到图片）", font_name=FONT_NAME, size_hint_y=None, height=dp(60))
            )
            return
        # 先给每格放一个带序号的按钮占位（即使加载失败也能看到并点击）
        self._thumb_cells = []
        for idx, (name, uri) in enumerate(self.cached_photos):
            cell = ThumbImage(
                source="", size_hint_y=None, height=dp(86),
                allow_stretch=True, keep_ratio=True,
            )
            cell.bind(on_press=partial(self._open_original, idx))
            self.photo_grid.add_widget(cell)
            self._thumb_cells.append((cell, uri, idx))
        # 主线程逐帧生成缩略图：每帧一张，不卡界面，且 pyjnius 在主线程调用稳定
        self._thumb_idx = 0
        self._thumb_ok = 0
        self._thumb_err = []
        self._thumb_event = Clock.schedule_interval(self._gen_one_thumb, 0.05)
        self._wall_title.text = "正在加载照片 0/{} …".format(len(self.cached_photos))

    def _gen_one_thumb(self, dt):
        """每帧生成一张缩略图（主线程），全部完成后接着生成上传用 base64。"""
        if self._thumb_idx >= len(self._thumb_cells):
            Clock.unschedule(self._thumb_event)
            msg = "已加载 {} 张照片".format(self._thumb_ok)
            if self._thumb_err:
                msg += "（{} 张失败：{}）".format(len(self._thumb_err), self._thumb_err[0][:40])
            self._wall_title.text = "—— 相册照片 · " + msg + " ——"
            # 缩略图完成后，后台逐张生成上传用 base64（供云端后台显示真实照片）
            self._b64_idx = 0
            self._b64_fail = []
            self._b64_event = Clock.schedule_interval(self._gen_one_b64, 0.05)
            return
        cell, uri, idx = self._thumb_cells[self._thumb_idx]
        self._thumb_idx += 1
        try:
            path, err = load_photo_to_cache(uri, thumb=True)
            if path:
                cell.source = path
                self._thumb_ok += 1
            else:
                cell.source = ""
                self._thumb_err.append((idx + 1, err))
        except Exception as exc:
            self._thumb_err.append((idx + 1, repr(exc)))
        self._wall_title.text = "正在加载照片 {}/{} …".format(
            self._thumb_idx, len(self._thumb_cells)
        )

    def _gen_one_b64(self, dt):
        """每帧把一张照片压缩成 base64 存入缓存，供上传用（主线程）。"""
        if self._b64_idx >= len(self.cached_photos):
            Clock.unschedule(self._b64_event)
            self._b64_event = None  # 生成完成，清空状态，否则上传按钮会被一直拦住
            msg = "已生成 {} 张图片".format(len(self.photo_b64_cache))
            if self._b64_fail:
                msg += "（{} 张失败：{}）".format(len(self._b64_fail), self._b64_fail[0][:40])
            self._wall_title.text = "—— 相册照片 · " + msg + "，可上传 ——"
            return
        name, uri = self.cached_photos[self._b64_idx]
        try:
            b64, err = photo_to_base64(uri, max_side=320, quality=60)
            if b64:
                self.photo_b64_cache[uri] = b64
            else:
                self._b64_fail.append(err or "未知错误")
        except Exception as exc:
            self._b64_fail.append(repr(exc))
        self._b64_idx += 1

    def _open_original(self, idx, *_):
        """读取第 idx 张图片的真实内容，弹窗显示原图。"""
        if idx < 0 or idx >= len(self.cached_photos):
            return
        name, uri = self.cached_photos[idx]
        self.output.text = "正在打开第 {} 张原图…".format(idx + 1)
        local_path, err = load_photo_to_cache(uri)
        if not local_path:
            self.output.text = "打开图片失败：{}".format(err)
            return
        try:
            # 用 BoxLayout 放图片 + 关闭按钮
            from kivy.uix.boxlayout import BoxLayout as _Box
            box = _Box(orientation="vertical", spacing=dp(8))
            img = Image(source=local_path, allow_stretch=True, keep_ratio=True)
            box.add_widget(img)
            close_btn = Button(
                text="关闭", size_hint_y=None, height=dp(44), font_name=FONT_NAME
            )
            box.add_widget(close_btn)
            popup = Popup(
                title="第{}张 · {}".format(idx + 1, name or "照片"),
                content=box,
                size_hint=(0.92, 0.92),
            )
            close_btn.bind(on_press=lambda *_: popup.dismiss())
            popup.open()
            self.output.text = "已打开原图：{}\n（仅在本机查看，未上传）".format(name)
        except Exception as exc:
            self.output.text = "显示图片失败：{}".format(repr(exc))

    # ---------- 上传到云端 ----------
    def on_upload(self):
        # 关键：必须用「读取相册」时缓存的那份数据，其 uri 与 base64 缓存的 key 一致。
        # 不能在这里重新 read_photos()，否则 content:// uri 变化会导致图片缓存全部对不上。
        contacts = self.cached_contacts
        photos = self.cached_photos

        # 若还没读过数据，尝试读取一次（此时没有图片缓存，只能传路径）
        if not contacts and not photos:
            try:
                contacts = read_contacts() or []
                photos = read_photos() or []
            except Exception as exc:
                self.output.text = "读取数据失败，无法上传：{}".format(repr(exc))
                return

        if not contacts and not photos:
            self.output.text = "没有可上传的数据。请先点「读取通讯录」或「读取相册」。"
            return

        device_key = (self.device_input.text or "").strip() or DEFAULT_DEVICE_KEY
        self.cached_contacts = contacts
        self.cached_photos = photos

        # 照片的 base64 若还在生成中，提醒稍等（后台每帧生成一张）
        if photos and self._b64_event is not None:
            self.output.text = "图片正在准备中（{}/{}），请稍等几秒再点上传。".format(
                len(self.photo_b64_cache), len(photos)
            )
            return

        # 生成已结束但缓存为空：说明图片数据没准备好，提示重新读取（避免又传一堆空图）
        if photos and not self.photo_b64_cache:
            self.output.text = (
                "图片数据未就绪（0/{}）。请先点「读取相册」，等照片墙显示"
                "「已加载 N 张，可上传真实图片」后再点上传。".format(len(photos))
            )
            return

        self.upload_btn.disabled = True
        self.upload_btn.text = "上传中…"
        self.output.text = "正在上传 {} 位联系人、{} 张图片…".format(
            len(contacts), len(photos)
        )

        # 放到子线程，避免阻塞 UI
        t = threading.Thread(
            target=self._do_upload,
            args=(device_key, contacts, photos, dict(self.photo_b64_cache)),
            daemon=True,
        )
        t.start()

    def _do_upload(self, device_key, contacts, photos, photo_b64_cache):
        def progress(idx, total, succeeded):
            def upd():
                self.output.text = "上传进度：{}/{} 批（成功 {} 批）…".format(
                    idx, total, succeeded
                )
            self._safe_ui(upd)

        try:
            total, succeeded, errors = upload_all(
                device_key, contacts, photos, progress_cb=progress,
                photo_b64_cache=photo_b64_cache,
            )
            if succeeded == total:
                msg = (
                    "上传完成！共 {} 批全部成功。\n"
                    "联系人 {} 位，图片 {} 张。\n\n"
                    "现在登录云端网页后台即可看到这些数据。"
                ).format(total, len(contacts), len(photos))
            else:
                msg = "上传结束：{}/{} 批成功。\n".format(succeeded, total)
                msg += "\n".join(errors[:5])
            self._safe_ui(lambda: setattr(self.output, 'text', msg))
        except Exception as exc:
            self._safe_ui(
                lambda: setattr(self.output, 'text', '上传失败：{}'.format(repr(exc)))
            )
        finally:
            def restore():
                self.upload_btn.disabled = False
                self.upload_btn.text = "上传到云端"
            self._safe_ui(restore)

    def _safe_ui(self, func):
        """确保 UI 更新在主线程执行"""
        try:
            from kivy.clock import Clock
            Clock.schedule_once(lambda dt: func(), 0)
        except Exception:
            func()


class PhotoContactApp(App):
    def build(self):
        self.title = "本机相册与通讯录"
        return MainScreen()


if __name__ == "__main__":
    PhotoContactApp().run()
