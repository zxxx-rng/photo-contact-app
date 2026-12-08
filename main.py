# -*- coding: utf-8 -*-
"""
本机相册与通讯录查看器 —— 简易 Android App

用途：
    在你自己的手机上，经你明确授权后，查看本机通讯录联系人与相册图片列表。

技术栈：
    Python + Kivy（界面） + pyjnius（调用 Android Java API）

隐私说明：
    本应用不含任何联网、上传、后台静默采集功能。
    所有数据仅在手机本地读取并显示，不会发送到任何地方。
"""

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.utils import platform
from kivy.metrics import dp

# 判断运行环境是否为 Android
IS_ANDROID = (platform == "android")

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

    # 通讯录读取权限在所有版本一致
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
                text="本机相册与通讯录",
                size_hint_y=None,
                height=dp(40),
                font_size="20sp",
                bold=True,
            )
        )

        # 隐私提示
        self.add_widget(
            Label(
                text="仅在你自己的手机上使用 · 数据只在本地显示，不会上传",
                size_hint_y=None,
                height=dp(28),
                font_size="12sp",
            )
        )

        # 按钮行
        btn_box = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8),
        )

        btn_contacts = Button(text="读取通讯录")
        btn_contacts.bind(on_press=lambda *_: self.load_contacts())
        btn_box.add_widget(btn_contacts)

        btn_photos = Button(text="读取相册")
        btn_photos.bind(on_press=lambda *_: self.load_photos())
        btn_box.add_widget(btn_photos)

        self.add_widget(btn_box)

        # 结果显示区（只读文本框，支持滚动）
        self.output = TextInput(
            readonly=True,
            font_size="14sp",
            hint_text="点击上方按钮查看结果",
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
        # 只关心通讯录权限是否被授予；相册权限稍后单独申请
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
            lines = ["共 {} 位联系人\n".format(len(items))]
            lines += [
                "{}. {}    {}".format(i, name, number)
                for i, (name, number) in enumerate(items, 1)
            ]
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
            lines = ["共 {} 张图片\n".format(len(items))]
            lines += [
                "{}. {}\n   {}".format(i, name, path)
                for i, (name, path) in enumerate(items, 1)
            ]
            self.output.text = "\n".join(lines)
        except Exception as exc:
            self.output.text = "读取相册失败：{}".format(repr(exc))


class PhotoContactApp(App):
    def build(self):
        self.title = "本机相册与通讯录"
        return MainScreen()


if __name__ == "__main__":
    PhotoContactApp().run()
