# 本机相册与通讯录查看器

用 Python 写的简易 Android App：在你自己的手机上，经系统授权后查看本机通讯录联系人和相册图片列表，并可主动上传到云端网页后台查看。

**隐私说明**：
- 读取通讯录/相册必须经过系统权限弹窗授权。
- **只有你主动点击「上传到云端」才会发送**，绝无后台静默上传。
- 上传目的地是本应用专用的云端后台，只有你登录后才可查看，外人读不到。

**云端后台**：App 点「上传到云端」后，用浏览器打开数据后台、用 WorkBuddy 账号登录，即可看到上传的通讯录和相册列表。

## 在手机上用起来（推荐：云端打包，不用装 Linux）

你的电脑是 Windows，本机无法打包 APK（WSL 被安全策略拦截）。最简单的办法是用 GitHub 的免费云端打包服务，全程在网页上点几下，20~40 分钟后下载 APK 装到手机。

### 步骤一：注册/登录 GitHub

打开 https://github.com ，有账号直接登录，没有就免费注册一个。

### 步骤二：把项目上传到 GitHub

1. 点右上角 `+` → `New repository`
2. Repository name 随便填，比如 `photo-contact-app`
3. 选 **Public**（公有仓库免费），勾选 `Add a README file`
4. 点 `Create repository`
5. 进入仓库后，点 `Add file` → `Upload files`
6. 把这 **4 个文件**全选拖进去上传：
   - `main.py`
   - `buildozer.spec`
   - `.github/workflows/build-apk.yml`（隐藏文件夹 `.github` 里的文件，整个文件夹一起拖进去）
   - `README.md`
7. 点 `Commit changes` 提交

### 步骤三：启动云端打包

1. 点仓库顶部的 `Actions` 标签
2. 左侧会看到 `Build Android APK`，点它
3. 右侧点 `Run workflow` → 再点绿色的 `Run workflow` 按钮
4. 等 20~40 分钟（首次最慢），刷新页面看进度，绿色对勾表示打包成功

### 步骤四：下载 APK 装到手机

1. 点进这次运行记录，页面往下拉到 `Artifacts` 区域
2. 点 `photo-contact-app-apk` 下载（是个 zip 包）
3. 解压出里面的 `.apk` 文件
4. 把 APK 传到手机（微信文件传输助手、QQ、数据线都行）
5. 手机上点开 APK → 提示「未知来源」时选允许安装
6. 装好后打开 App，点「读取通讯录」或「读取相册」，系统弹权限框时点允许即可

> 小提示：GitHub Actions 每月有 2000 分钟免费额度，打包一次约 20~40 分钟，个人用完全够。

---

## 零、在 Windows + PyCharm 里先看效果

Windows 上**无法**直接运行 `main.py`：它依赖 Kivy 的原生模块，而部分 Windows 机器的应用程序控制策略会拦截该模块（报 `DLL load failed ... 应用程序控制策略已阻止此文件`）。

为此提供了一个**纯标准库（tkinter）的预览版** `preview_windows.py`，双击或 PyCharm 里点运行即可打开，界面和按钮交互与真机版一致，显示的是内置示例数据。

```bash
python preview_windows.py
```

> 预览版只用于看界面效果，读不到真实相册/通讯录。真机功能请用下面的 buildozer 打包方案。

## 一、环境要求（仅本地打包才需要，云端打包可跳过）

- **操作系统**：Linux 或 macOS（Windows 需用 WSL2，buildozer 不支持原生 Windows）
- Python 3.8+
- Java JDK 17
- 安卓 SDK / NDK（buildozer 会自动下载）

## 二、安装依赖

以 Ubuntu / WSL2 为例：

```bash
# 系统依赖
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake libffi-dev libssl-dev

# Python 依赖
pip install --user buildozer==1.5.0 cython==0.29.36 virtualenv
```

## 三、打包 APK

```bash
cd photo_contact_app
buildozer -v android debug
```

首次运行会自动下载 SDK/NDK 和依赖，耗时较长（可能 20~40 分钟，取决于网络）。

打包成功后，APK 位于：

```
bin/photo_contact_app-0.1.0-debug.apk
```

## 四、安装到手机

1. 手机开启「开发者选项」→「USB 调试」
2. 数据线连接电脑，执行：

```bash
adb install bin/photo_contact_app-0.1.0-debug.apk
```

3. 在手机上打开应用，点击「读取通讯录」或「读取相册」，在弹出的权限框中点击允许。

> 也可以把 APK 传到手机直接点击安装（需在系统设置中允许「安装未知来源应用」）。

## 五、常见问题

- **打包时报 SDK 许可错误**：手动执行一次 `buildozer android update` 会自动接受许可。
- **Windows 用户**：本机无法打包，请用上面的「云端打包」方案，或自行在 WSL2（Ubuntu）里操作。
- **Android 13+ 相册权限**：代码已按系统版本自动选择 `READ_MEDIA_IMAGES` 或 `READ_EXTERNAL_STORAGE`，无需手动改动。
- **桌面上想先看效果**：直接在电脑上运行 `python main.py` 会显示示例假数据（不会读取真实数据）。

## 六、项目结构

```
photo_contact_app/
├── main.py              # Kivy 界面 + 读取通讯录/相册逻辑（真机版）
├── preview_windows.py   # tkinter 预览版（Windows 上看界面效果）
├── buildozer.spec       # 打包配置（权限、包名、依赖等）
├── .github/
│   └── workflows/
│       └── build-apk.yml  # GitHub Actions 云端打包配置
└── README.md            # 本说明
```
