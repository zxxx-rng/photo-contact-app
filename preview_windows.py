# -*- coding: utf-8 -*-
"""
Windows 预览版 —— 用标准库 tkinter 模拟 Android App 的界面和交互。

用途：
    在 Windows / PyCharm 里直接运行，查看界面效果和操作流程。
    显示的数据是内置示例（假数据），不会读取你电脑或手机的真实数据。

真机版本请用 main.py + buildozer 打包成 APK 安装到手机。
"""

import tkinter as tk
from tkinter import ttk
from tkinter import messagebox

# 与 main.py 保持一致的示例数据
SAMPLE_CONTACTS = [
    ("示例联系人（桌面调试）", "13800000000"),
    ("张三（桌面调试）", "13900000000"),
    ("李四（桌面调试）", "13700000000"),
]

SAMPLE_PHOTOS = [
    ("sample_1.jpg", "content://media/external/images/media/1001"),
    ("sample_2.jpg", "content://media/external/images/media/1002"),
    ("sample_3.jpg", "content://media/external/images/media/1003"),
]


class App:
    def __init__(self, root):
        self.root = root
        root.title("本机相册与通讯录 - Windows 预览版")
        root.geometry("680x480")
        root.minsize(520, 360)

        # 标题
        title = ttk.Label(
            root, text="本机相册与通讯录",
            font=("Microsoft YaHei", 16, "bold"),
        )
        title.pack(pady=(16, 2))

        # 提示
        ttk.Label(
            root,
            text="预览模式 · 显示的是示例数据，真实数据请在手机 APK 中查看",
            font=("Microsoft YaHei", 9),
            foreground="#888888",
        ).pack()

        # 按钮行
        btn_frame = ttk.Frame(root)
        btn_frame.pack(pady=12)
        ttk.Button(
            btn_frame, text="读取通讯录", width=16,
            command=self.show_contacts,
        ).pack(side="left", padx=6)
        ttk.Button(
            btn_frame, text="读取相册", width=16,
            command=self.show_photos,
        ).pack(side="left", padx=6)

        # 结果区（带滚动条）
        text_frame = ttk.Frame(root)
        text_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.output = tk.Text(
            text_frame, wrap="word", font=("Microsoft YaHei", 10),
            state="disabled",
        )
        scrollbar = ttk.Scrollbar(
            text_frame, orient="vertical", command=self.output.yview
        )
        self.output.configure(yscrollcommand=scrollbar.set)
        self.output.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self._set_text("点击上方按钮查看结果。")

    def _set_text(self, text):
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")

    def show_contacts(self):
        lines = ["共 {} 位联系人（示例数据）\n".format(len(SAMPLE_CONTACTS))]
        lines += [
            "{}. {}    {}".format(i, name, number)
            for i, (name, number) in enumerate(SAMPLE_CONTACTS, 1)
        ]
        self._set_text("\n".join(lines))

    def show_photos(self):
        lines = ["共 {} 张图片（示例数据）\n".format(len(SAMPLE_PHOTOS))]
        lines += [
            "{}. {}\n   {}".format(i, name, path)
            for i, (name, path) in enumerate(SAMPLE_PHOTOS, 1)
        ]
        self._set_text("\n".join(lines))


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
