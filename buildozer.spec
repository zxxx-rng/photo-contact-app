[app]

# 应用标题（桌面图标下方的名字）
title = 本机相册与通讯录

# 包名（域名反写 + 应用名，卸载/升级时靠它识别）
package.name = photo_contact_app
package.domain = org.example

# 源码目录与包含的文件类型
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf,otf

# 版本
version = 0.1.0

# 依赖：python3、kivy，pyjnius 由 p4a 提供但显式声明更稳妥
requirements = python3,kivy,pyjnius

# 屏幕方向
orientation = portrait

# 是否全屏
fullscreen = 0

# Android API 级别（用较新的版本以兼容 READ_MEDIA_IMAGES）
# 不硬编码 NDK 版本，让 buildozer 自动选与当前版本兼容的 NDK
android.api = 34
android.minapi = 21
android.sdk = 34

# 关键修复：p4a 的 master 分支有 capture_logging 兼容性 bug（pip 新版移除了该 API），
# develop 分支已修复。指定 develop 避免云端构建失败。
p4a.branch = develop

# 只打包 arm64-v8a（覆盖绝大多数现代安卓机），减少构建时间和出错概率
android.archs = arm64-v8a

# 权限声明：通讯录 + 相册（新旧两种都声明，覆盖不同系统版本）
android.permissions = android.permission.READ_CONTACTS, android.permission.READ_EXTERNAL_STORAGE, android.permission.READ_MEDIA_IMAGES

# 是否使用 Kotlin/Java 辅助类（本项目纯 Python，无需）
android.enable_androidx = 0

# 应用图标（可选，留空用默认）
# icon.filename = icon.png

# 启动画面（可选）
# presplash.filename = presplash.png

[buildozer]

log_level = 2
warn_on_root = 0
[app]

# 应用标题（桌面图标下方的名字）
title = 本机相册与通讯录

# 包名（域名反写 + 应用名，卸载/升级时靠它识别）
package.name = photo_contact_app
package.domain = org.example

# 源码目录与包含的文件类型
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf,otf

# 版本
version = 0.1.0

# 依赖：python3、kivy，pyjnius 由 p4a 提供但显式声明更稳妥
requirements = python3,kivy,pyjnius

# 屏幕方向
orientation = portrait

# 是否全屏
fullscreen = 0

# Android API 级别（用较新的版本以兼容 READ_MEDIA_IMAGES）
# 不硬编码 NDK 版本，让 buildozer 自动选与当前版本兼容的 NDK
android.api = 34
android.minapi = 21
android.sdk = 34

# 权限声明：通讯录 + 相册（新旧两种都声明，覆盖不同系统版本）
android.permissions = android.permission.READ_CONTACTS, android.permission.READ_EXTERNAL_STORAGE, android.permission.READ_MEDIA_IMAGES

# 是否使用 Kotlin/Java 辅助类（本项目纯 Python，无需）
android.enable_androidx = 0

# 应用图标（可选，留空用默认）
# icon.filename = icon.png

# 启动画面（可选）
# presplash.filename = presplash.png

[buildozer]

log_level = 2
warn_on_root = 0
