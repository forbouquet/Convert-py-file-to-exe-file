import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox
import subprocess
import threading
import os
import sys
import shutil
import textwrap
import ctypes
from ctypes import wintypes

class PyToExePackager(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(".py打包.exe工具 V0.5")
        self.geometry("700x620")
        self.resizable(True, True)
        
        # 变量
        self.py_file_path = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.icon_file_path = tk.StringVar()  # 图标文件路径变量
        self.is_packaging = False
        self.add_data_files = tk.StringVar()  # 附加文件路径变量
        
        # 创建界面
        self.create_widgets()
        
        # 检查PyInstaller是否安装
        self.check_pyinstaller()

    def create_widgets(self):
        # 顶部框架 - 文件选择
        top_frame = tk.Frame(self, padx=10, pady=10)
        top_frame.pack(fill=tk.X)
        
        # 选择Python文件
        tk.Label(top_frame, text="Python文件:").grid(row=0, column=0, sticky=tk.W, pady=5)
        tk.Entry(top_frame, textvariable=self.py_file_path, width=60).grid(row=0, column=1, padx=5, pady=5)
        tk.Button(top_frame, text="选择.py文件", command=self.select_py_file, width=15).grid(row=0, column=2, padx=5, pady=5)
        
        # 输出目录
        tk.Label(top_frame, text="输出目录:").grid(row=1, column=0, sticky=tk.W, pady=5)
        tk.Entry(top_frame, textvariable=self.output_dir, width=60).grid(row=1, column=1, padx=5, pady=5)
        tk.Button(top_frame, text="选择输出目录", command=self.select_output_dir, width=15).grid(row=1, column=2, padx=5, pady=5)
        
        # 选择图标文件
        tk.Label(top_frame, text="图标文件(没有则忽略):").grid(row=2, column=0, sticky=tk.W, pady=5)
        tk.Entry(top_frame, textvariable=self.icon_file_path, width=60).grid(row=2, column=1, padx=5, pady=5)
        tk.Button(top_frame, text="选择.ico文件", command=self.select_icon_file, width=15).grid(row=2, column=2, padx=5, pady=5)
        # 添加严格的格式提示
        tk.Label(top_frame, text="* 必须是真正的 .ico 格式，非 .ico 文件将被拒绝", fg="red", font=("Arial", 9)).grid(row=3, column=1, sticky=tk.W)

        # 中间框架 - 选项
        options_frame = tk.Frame(self, padx=10, pady=5)
        options_frame.pack(fill=tk.X)
        
        self.hide_console = tk.BooleanVar(value=False) # 隐藏控制台复选框
        console_check = tk.Checkbutton(options_frame, text="打包的程序将隐藏控制台窗口(仅GUI程序)", variable=self.hide_console)
        console_check.pack(side=tk.LEFT)
        
        # 红色感叹号提示按钮
        warning_btn = tk.Button(
            options_frame, text="勾选前点我!", fg="red", font=("Arial", 10, "bold"),
            width=10, height=1, bd=0, command=self.show_console_warning
        )
        warning_btn.pack(side=tk.LEFT, padx=2)
        
        self.clean_temp = tk.BooleanVar(value=True)
        tk.Checkbutton(options_frame, text="打包后自动清理临时文件", variable=self.clean_temp).pack(side=tk.LEFT, padx=20)
        
        # 附加文件选择框架
        add_data_frame = tk.Frame(self, padx=10, pady=5)
        add_data_frame.pack(fill=tk.X)
        tk.Label(add_data_frame, text="打包附加文件(没有则忽略):").grid(row=0, column=0, sticky=tk.W, pady=5)
        tk.Entry(add_data_frame, textvariable=self.add_data_files, width=60).grid(row=0, column=1, padx=5, pady=5)
        tk.Button(add_data_frame, text="选择文件", command=self.select_add_data_files, width=10).grid(row=0, column=2, padx=5, pady=5)
        tk.Label(add_data_frame, text="注：支持多选DLL/图片等资源，打包后与exe同目录", fg="gray", font=("Arial", 9)).grid(row=1, column=1, sticky=tk.W)
        
        # 打包按钮
        button_frame = tk.Frame(self, padx=10, pady=10)
        button_frame.pack(fill=tk.X)
        self.package_button = tk.Button(button_frame, text="打包EXE", command=self.start_package, width=20, height=2, font=("Arial", 12, "bold"), bg="#4CAF50", fg="white")
        self.package_button.pack()
        
        # 日志输出区域
        log_frame = tk.Frame(self, padx=10, pady=5)
        log_frame.pack(fill=tk.BOTH, expand=True)
        tk.Label(log_frame, text="打包日志:").pack(anchor=tk.W)
        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, width=80, height=15)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.config(state=tk.DISABLED)
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = tk.Label(self, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def show_console_warning(self):
        """显示隐藏控制台的警告信息"""
        messagebox.showwarning(
            "重要提示",
            "请确认你的py程序是图形化程序才勾选！\n\n"
            "如果不清楚程序类型或者是命令行程序，严禁勾选此选项。\n\n"
            "错误勾选会导致程序运行后没有任何窗口显示，只能在任务管理器中结束进程。"
        )

    def get_python_executable(self):
        """ 获取正确的Python解释器路径 """
        if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
            self.log("检测到程序已打包为EXE，正在查找系统Python解释器...")
            python_paths = [
                "python.exe", "python3.exe",
                os.path.join(os.environ.get('PYTHONHOME', ''), 'python.exe'),
            ]
            common_paths = [
                r"C:\Python312\python.exe", r"C:\Python311\python.exe", r"C:\Python310\python.exe", r"C:\Python39\python.exe",
                r"C:\Program Files\Python312\python.exe", r"C:\Program Files\Python311\python.exe", r"C:\Program Files\Python310\python.exe", r"C:\Program Files\Python39\python.exe",
                os.path.join(os.environ.get('LOCALAPPDATA', ''), r'Programs\Python\Python312\python.exe'),
                os.path.join(os.environ.get('LOCALAPPDATA', ''), r'Programs\Python\Python311\python.exe'),
                os.path.join(os.environ.get('LOCALAPPDATA', ''), r'Programs\Python\Python310\python.exe'),
                os.path.join(os.environ.get('LOCALAPPDATA', ''), r'Programs\Python\Python39\python.exe'),
            ]
            python_paths.extend(common_paths)
            for python_path in python_paths:
                try:
                    result = subprocess.run([python_path, "-c", "import sys; print(sys.executable)"], capture_output=True, text=True, timeout=3)
                    if result.returncode == 0:
                        self.log(f"找到系统Python解释器: {python_path}")
                        return python_path
                except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.CalledProcessError):
                    continue
            raise RuntimeError("无法找到系统Python解释器！\n请确保已安装Python并添加到系统环境变量PATH中。")
        else:
            return sys.executable

    def check_pyinstaller(self):
        """检查PyInstaller是否安装"""
        try:
            python_exe = self.get_python_executable()
            subprocess.run([python_exe, "-m", "PyInstaller", "--version"], capture_output=True, text=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError, RuntimeError) as e:
            self.log(f"警告: 未找到PyInstaller: {str(e)}", "warning")
            self.log("正在尝试自动安装PyInstaller...", "info")
            self.install_pyinstaller()

    def install_pyinstaller(self):
        """自动安装PyInstaller"""
        def install_thread():
            try:
                python_exe = self.get_python_executable()
                result = subprocess.run([python_exe, "-m", "pip", "install", "pyinstaller"], capture_output=True, text=True)
                if result.returncode == 0:
                    self.log("PyInstaller安装成功！", "success")
                else:
                    self.log(f"PyInstaller安装失败: {result.stderr}", "error")
                    messagebox.showerror("错误", "PyInstaller安装失败！\n请手动执行：pip install pyinstaller")
            except Exception as e:
                self.log(f"安装出错: {str(e)}", "error")
        threading.Thread(target=install_thread, daemon=True).start()

    def select_py_file(self):
        file_path = filedialog.askopenfilename(title="选择Python文件", filetypes=[("Python文件", "*.py"), ("所有文件", "*.*")])
        if file_path:
            self.py_file_path.set(file_path)
            default_dir = os.path.dirname(file_path)
            self.output_dir.set(default_dir)
            self.log(f"已选择文件: {file_path}")

    def select_output_dir(self):
        dir_path = filedialog.askdirectory(title="选择输出目录")
        if dir_path:
            self.output_dir.set(dir_path)
            self.log(f"已选择输出目录: {dir_path}")

    def select_icon_file(self):
        """选择图标文件，严格校验格式"""
        file_path = filedialog.askopenfilename(
            title="选择图标文件",
            filetypes=[("ICO图标文件", "*.ico"), ("所有文件", "*.*")]
        )
        if file_path:
            # 严格校验扩展名
            if not file_path.lower().endswith('.ico'):
                messagebox.showerror("格式错误", "PyInstaller只支持标准的 .ico 格式图标。\n请使用真正的 .ico 文件，而不是其他格式改后缀的文件。")
                return
            
            # 检查文件是否存在
            if not os.path.exists(file_path):
                messagebox.showerror("文件错误", "选择的图标文件不存在！")
                return
            
            self.icon_file_path.set(file_path)
            self.log(f"✅ 已选择有效的图标文件: {file_path}")

    def select_add_data_files(self):
        file_paths = filedialog.askopenfilenames(title="选择附加文件（可多选）", filetypes=[("所有文件", "*.*")])
        if file_paths:
            self.add_data_files.set(";".join(file_paths))
            self.log(f"已选择 {len(file_paths)} 个附加文件")

    def log(self, message, level="info"):
        self.log_text.config(state=tk.NORMAL)
        tag = level
        color = "black"
        if level == "error": color = "red"
        elif level == "success": color = "green"
        elif level == "warning": color = "orange"
        
        self.log_text.tag_config(tag, foreground=color)
        self.log_text.insert(tk.END, message + "\n", tag)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def start_package(self):
        if self.is_packaging:
            messagebox.showwarning("警告", "正在打包中，请稍候...")
            return

        py_file = self.py_file_path.get().strip()
        output_dir = self.output_dir.get().strip()
        
        if not py_file or not os.path.exists(py_file):
            messagebox.showerror("错误", "请先选择有效的Python文件！")
            return
        if not output_dir:
            messagebox.showerror("错误", "请选择输出目录！")
            return
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        # 检查同名文件
        file_name = os.path.splitext(os.path.basename(py_file))[0]
        exe_path = os.path.join(output_dir, f"{file_name}.exe")
        
        if os.path.exists(exe_path):
            reply = messagebox.askyesno("确认覆盖", f"输出目录中已存在同名文件:\n{file_name}.exe\n\n是否要覆盖？")
            if not reply:
                self.log("用户取消覆盖，打包终止。", "warning")
                return
            self.log(f"用户选择覆盖现有文件: {exe_path}")

        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
        
        self.is_packaging = True
        self.package_button.config(state=tk.DISABLED, text="打包中...")
        self.status_var.set("正在打包...")
        
        threading.Thread(target=self.package_thread, args=(py_file, output_dir), daemon=True).start()

    def package_thread(self, py_file, output_dir):
        try:
            python_exe = self.get_python_executable()
            file_name = os.path.splitext(os.path.basename(py_file))[0]
            build_temp_dir = os.path.join(output_dir, "build_temp")
            
            cmd = [
                python_exe, "-m", "PyInstaller",
                "--onefile",
                "--distpath", output_dir,
                "--workpath", build_temp_dir,
                "--specpath", output_dir,
                "--noconfirm",
            ]
            
            if self.hide_console.get():
                cmd.append("--noconsole")
            
            # 处理图标 - 增加详细日志
            icon_file = self.icon_file_path.get().strip()
            if icon_file:
                if os.path.exists(icon_file):
                    if icon_file.lower().endswith('.ico'):
                        cmd.extend(["--icon", icon_file])
                        runtime_hook = self.create_icon_runtime_hook(icon_file, build_temp_dir, file_name)
                        cmd.extend(["--runtime-hook", runtime_hook])
                        cmd.extend(["--add-data", f"{icon_file};_pyicon"])
                        self.log(f"🔧 正在应用自定义图标: {os.path.basename(icon_file)}")
                        self.log(f"📁 图标文件路径: {icon_file}")
                        self.log(f"📊 文件大小: {os.path.getsize(icon_file)} 字节")
                        self.log("🪟 已注入运行时图标钩子，窗口左上角和任务栏图标也会使用该 ico。")
                    else:
                        self.log(f"❌ 图标文件 {icon_file} 不是.ico格式，图标设置将失败。", "error")
                else:
                    self.log("❌ 图标文件不存在，将使用默认图标。", "error")
            else:
                self.log("ℹ️ 未选择图标文件，使用默认图标。")
            
            # 处理附加文件
            add_data_str = self.add_data_files.get().strip()
            if add_data_str:
                add_data_list = add_data_str.split(";")
                for file_path in add_data_list:
                    file_path = file_path.strip()
                    if file_path and os.path.exists(file_path):
                        cmd.extend(["--add-data", f"{file_path};."])
            
            cmd.append(py_file)
            
            self.log(f"🚀 执行命令: {' '.join(cmd)}")
            self.log("-" * 60)
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, universal_newlines=True)
            
            for line in iter(process.stdout.readline, ''):
                if line:
                    self.log(line.strip())
            
            process.wait()
            self.log("-" * 60)
            
            if process.returncode == 0:
                exe_path = os.path.join(output_dir, f"{file_name}.exe")
                if os.path.exists(exe_path):
                    self.log("✅ 打包成功！", "success")
                    
                    # 刷新图标缓存
                    self.refresh_icon_cache(exe_path)
                    
                    # 显示成功消息
                    self.show_success_message(exe_path, icon_file)
                    
                    # 清理临时文件
                    if self.clean_temp.get():
                        self.clean_temporary_files(output_dir)
                else:
                    self.log("❌ 打包失败：未找到生成的EXE文件", "error")
            else:
                self.log(f"❌ 打包失败，返回码: {process.returncode}", "error")
                messagebox.showerror("错误", "打包失败！请查看日志了解详细信息。")
                
        except Exception as e:
            self.log(f"❌ 出错: {str(e)}", "error")
            messagebox.showerror("错误", str(e))
        finally:
            self.is_packaging = False
            self.package_button.config(state=tk.NORMAL, text="打包EXE")
            self.status_var.set("就绪")

    def refresh_icon_cache(self, exe_path):
        """刷新Windows图标缓存"""
        try:
            # 加载shell32.dll
            shell32 = ctypes.WinDLL('shell32.dll')
            
            # 定义SHChangeNotify函数
            SHCNE_UPDATEITEM = 0x00002000
            SHCNF_PATHW = 0x0005
            
            # 调用SHChangeNotify来刷新图标缓存
            shell32.SHChangeNotify(SHCNE_UPDATEITEM, SHCNF_PATHW, None, None)
            
            self.log("🔄 已尝试刷新Windows图标缓存", "success")
        except Exception as e:
            self.log(f"❌ 刷新图标缓存失败: {str(e)}", "warning")

    def create_icon_runtime_hook(self, icon_file, build_temp_dir, app_name):
        """生成PyInstaller运行时钩子，让Tk窗口和任务栏也使用同一个图标"""
        os.makedirs(build_temp_dir, exist_ok=True)
        hook_path = os.path.join(build_temp_dir, "pyinstaller_icon_runtime_hook.py")
        icon_name = os.path.basename(icon_file)
        app_id = f"PyToExe.{app_name}"

        hook_code = textwrap.dedent(f"""
            import ctypes
            import os
            import sys

            _ICON_RELATIVE = os.path.join("_pyicon", {icon_name!r})
            _APP_ID = {app_id!r}

            def _bundle_dir():
                if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
                    return sys._MEIPASS
                return os.path.dirname(os.path.abspath(__file__))

            def _icon_path():
                return os.path.join(_bundle_dir(), _ICON_RELATIVE)

            def _set_app_id():
                if os.name != "nt":
                    return
                try:
                    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(_APP_ID)
                except Exception:
                    pass

            def _apply_icon(win):
                icon_path = _icon_path()
                if not os.path.exists(icon_path):
                    return
                for method_name in ("iconbitmap", "wm_iconbitmap"):
                    try:
                        getattr(win, method_name)(icon_path)
                    except Exception:
                        pass

            def _patch_tkinter():
                try:
                    import tkinter as tk
                except Exception:
                    return

                def _wrap_init(original):
                    def _init(self, *args, **kwargs):
                        original(self, *args, **kwargs)
                        try:
                            _apply_icon(self)
                        except Exception:
                            pass
                        try:
                            self.after_idle(lambda: _apply_icon(self))
                        except Exception:
                            pass
                    return _init

                for cls_name in ("Tk", "Toplevel"):
                    try:
                        cls = getattr(tk, cls_name)
                        cls.__init__ = _wrap_init(cls.__init__)
                    except Exception:
                        pass

            _set_app_id()
            _patch_tkinter()
        """).lstrip()

        with open(hook_path, "w", encoding="utf-8") as hook_file:
            hook_file.write(hook_code)

        return hook_path

    def show_success_message(self, exe_path, icon_file):
        """显示成功消息，根据是否有图标文件显示不同的提示"""
        # 获取exe文件所在的目录
        exe_directory = os.path.dirname(exe_path)
        
        msg = f"打包完成！\n文件位置: {exe_path}\n\n"
        
        if icon_file:
            msg += "【关于图标】\n"
            msg += "1. 如果资源管理器中图标未变，请重启电脑或等待几分钟刷新图标缓存。\n"
            msg += "2. 运行后的窗口左上角和任务栏图标也会使用同一个 .ico 文件。\n"
            msg += "3. 已尝试自动刷新Windows图标缓存，可能需要几秒钟才能生效。\n"
        
        msg += "\n是否打开输出目录？"
        
        if messagebox.askyesno("打包成功", msg):
            try:
                os.startfile(exe_directory)
            except Exception as e:
                self.log(f"❌ 打开目录失败: {str(e)}", "error")

    def clean_temporary_files(self, output_dir):
        """清理临时文件"""
        try:
            # 删除build_temp目录
            build_dir = os.path.join(output_dir, "build_temp")
            if os.path.exists(build_dir):
                shutil.rmtree(build_dir)
                self.log(f"✅ 已清理临时构建目录: {build_dir}")
            else:
                self.log("ℹ️ 临时构建目录不存在，跳过清理。")
            
            # 删除.spec文件
            spec_files = [f for f in os.listdir(output_dir) if f.endswith(".spec")]
            for spec_file in spec_files:
                spec_path = os.path.join(output_dir, spec_file)
                try:
                    os.remove(spec_path)
                    self.log(f"✅ 已删除spec文件: {spec_file}")
                except Exception as e:
                    self.log(f"❌ 删除spec文件失败: {str(e)}", "warning")
                    
        except Exception as e:
            self.log(f"❌ 清理临时文件时出错: {str(e)}", "error")

if __name__ == "__main__":
    app = PyToExePackager()
    app.mainloop()
