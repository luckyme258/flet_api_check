#!/usr/bin/env python3
"""
Flet API 检测工具

运行方式：
    python flet_api_detector.py           # 命令行模式，打印报告并保存 JSON 报告
    python flet_api_detector.py --json    # 仅输出 JSON 报告（标准输出）
    python flet_api_detector.py --gui     # 启动 tkinter GUI 进行检测

功能：
    - 检测当前环境中 Flet 的版本、组件、颜色系统、图标系统、事件和属性
    - 提供 JSON 报告
"""

import sys
import json
import os
from datetime import datetime

# ----------------------------------------------------------------------
# 检测核心类（延迟导入 flet）
# ----------------------------------------------------------------------
class FletAPIDetector:
    def __init__(self):
        self.results = {
            "detection_time": datetime.now().isoformat(),
            "python_version": sys.version,
            "flet_info": {},
            "components": {},
            "colors": {},
            "icons": {},
            "events": {},
            "controls": {},
            "usage_examples": {}  # 保留以备将来使用
        }
        self.ft = None

    def _import_flet(self):
        if self.ft is None:
            try:
                import flet as ft
                self.ft = ft
            except ImportError as e:
                raise ImportError("未找到 Flet 库，请先安装: pip install flet") from e
        return self.ft

    def detect_version(self):
        ft = self._import_flet()
        version_info = {}
        version_str = None

        # 优先使用 importlib.metadata
        try:
            from importlib.metadata import version
            import_ver = version("flet")
            version_info['importlib_version'] = import_ver
            version_str = import_ver
        except:
            pass

        # 尝试 __version__
        if hasattr(ft, '__version__'):
            v = ft.__version__
            if isinstance(v, str):
                version_info['__version__'] = v
                if not version_str:
                    version_str = v
            elif hasattr(v, '__version__') and isinstance(v.__version__, str):
                version_info['__version__'] = v.__version__
                if not version_str:
                    version_str = v.__version__

        # 尝试 version
        if hasattr(ft, 'version') and not version_str:
            v = ft.version
            if isinstance(v, str):
                version_info['version'] = v
                version_str = v
            elif hasattr(v, '__version__') and isinstance(v.__version__, str):
                version_info['version'] = v.__version__
                version_str = v.__version__

        # 尝试 VERSION
        if hasattr(ft, 'VERSION') and not version_str:
            v = ft.VERSION
            if isinstance(v, str):
                version_info['VERSION'] = v
                version_str = v

        # 最后尝试 pkg_resources（备用）
        if not version_str:
            try:
                import pkg_resources
                pip_ver = pkg_resources.get_distribution("flet").version
                version_info['pip_version'] = pip_ver
                version_str = pip_ver
            except:
                pass

        self.results["flet_info"]["version"] = version_info
        self.results["flet_info"]["version_string"] = version_str or "unknown"

        # 根据实际存在性判断风格（最可靠）
        self.results["flet_info"]["color_style"] = "ft.Colors" if hasattr(ft, 'Colors') else "string"
        self.results["flet_info"]["icon_style"] = "ft.icons" if hasattr(ft, 'icons') else "string"
        # API 风格以颜色系统为准
        self.results["flet_info"]["api_style"] = "new" if hasattr(ft, 'Colors') else "old"

        return version_info

    def detect_components(self):
        ft = self._import_flet()
        components = {}
        for name in dir(ft):
            if name.startswith('_'):
                continue
            obj = getattr(ft, name)
            # 只保留类（且首字母大写）
            if isinstance(obj, type) and name[0].isupper():
                components[name] = True
        self.results["components"] = components
        return components

    def detect_color_system(self):
        ft = self._import_flet()
        color_info = {
            "has_Colors": hasattr(ft, 'Colors'),
            "has_Color": hasattr(ft, 'Color'),
            "has_Theme": hasattr(ft, 'Theme'),
            "has_ThemeMode": hasattr(ft, 'ThemeMode'),
        }

        if color_info["has_Colors"]:
            color_consts = {}
            for name in dir(ft.Colors):
                if not name.startswith('_') and name.isupper():
                    color_consts[name] = True
            color_info["color_constants"] = color_consts

        self.results["colors"] = color_info
        return color_info

    def detect_icons(self):
        ft = self._import_flet()
        icons_info = {
            "has_icons": hasattr(ft, 'icons'),
            "has_Icons": hasattr(ft, 'Icons'),
        }
        icon_consts = {}

        # 优先使用 ft.icons
        if icons_info["has_icons"]:
            for name in dir(ft.icons):
                # 过滤私有属性和方法
                if not name.startswith('_') and not callable(getattr(ft.icons, name)):
                    icon_consts[name] = True

        # 如果 ft.Icons 也存在，合并常量（可能名称不同，但通常相同）
        if icons_info["has_Icons"]:
            for name in dir(ft.Icons):
                if not name.startswith('_') and not callable(getattr(ft.Icons, name)):
                    icon_consts[name] = True

        # 如果两者都不存在，则尝试 ft.Icon（较老版本）
        if not icon_consts and hasattr(ft, 'Icon'):
            # 某些旧版本中图标以 Icon 类的静态属性存在
            for name in dir(ft.Icon):
                if not name.startswith('_') and isinstance(getattr(ft.Icon, name), ft.IconData):
                    icon_consts[name] = True
            icons_info["has_icons"] = bool(icon_consts)  # 标记为可用

        icons_info["icon_constants"] = icon_consts
        self.results["icons"] = icons_info
        return icons_info

    def detect_events_and_callbacks(self):
        ft = self._import_flet()
        events = {
            "on_click": True,
            "on_change": True,
            "on_submit": True,
            "on_focus": True,
            "on_blur": True,
            "on_hover": True,
            "on_long_press": True,
            "on_scale_start": True,
            "on_scale_update": True,
            "on_scale_end": True,
        }

        # 针对特定组件扫描事件（尝试创建实例）
        for comp_name in ['FilePicker', 'Slider', 'TextField']:
            if hasattr(ft, comp_name):
                comp_cls = getattr(ft, comp_name)
                try:
                    # 尝试创建实例（某些组件可能需要参数，捕获异常）
                    instance = comp_cls()
                    comp_events = [attr for attr in dir(instance) if attr.startswith('on_') and callable(getattr(instance, attr))]
                except:
                    # 如果无法实例化，回退到类属性扫描
                    comp_events = [attr for attr in dir(comp_cls) if attr.startswith('on_') and callable(getattr(comp_cls, attr))]
                events[f"{comp_name}_events"] = comp_events

        self.results["events"] = events
        return events

    def detect_control_properties(self):
        ft = self._import_flet()
        control_props = {
            "common_properties": [
                "width", "height", "visible", "disabled", "opacity",
                "tooltip", "data", "key", "expand", "col", "offset"
            ],
            "alignment_properties": [
                "alignment", "vertical_alignment", "horizontal_alignment",
            ],
            "padding_margin": [
                "padding", "margin",
            ],
            "style_properties": [
                "bgcolor", "color", "border", "border_radius", "shadow"
            ]
        }

        # 扩展常用组件列表
        for comp_name in ['Text', 'Container', 'Slider', 'ElevatedButton', 'TextField', 'IconButton']:
            if hasattr(ft, comp_name):
                comp = getattr(ft, comp_name)
                # 获取所有非私有、非方法的属性（粗略）
                attrs = [attr for attr in dir(comp) if not attr.startswith('_') and not callable(getattr(comp, attr))]
                control_props[comp_name] = attrs

        self.results["controls"] = control_props
        return control_props

    def run_all_detections(self):
        self.detect_version()
        self.detect_components()
        self.detect_color_system()
        self.detect_icons()
        self.detect_events_and_callbacks()
        self.detect_control_properties()
        return self.results

    def print_report(self):
        """打印格式化的报告到控制台，并保存 JSON 报告"""
        if not self.results:
            self.run_all_detections()

        print("\n" + "=" * 60)
        print("FLET API 检测报告")
        print("=" * 60)

        # 版本信息
        print("\n【版本信息】")
        for key, value in self.results["flet_info"]["version"].items():
            if isinstance(value, str):
                print(f"  {key}: {value}")
            else:
                print(f"  {key}: {str(value)[:100]}")
        print(f"\n  版本字符串: {self.results['flet_info'].get('version_string', 'unknown')}")
        print(f"  API 风格: {self.results['flet_info'].get('api_style', 'unknown')}")
        print(f"  颜色风格: {self.results['flet_info'].get('color_style', 'unknown')}")
        print(f"  图标风格: {self.results['flet_info'].get('icon_style', 'unknown')}")

        # 组件统计
        components = self.results["components"]
        print(f"\n【组件统计】总共检测到 {len(components)} 个组件")
        core_components = ['AppBar', 'Container', 'Row', 'Column', 'Text',
                           'ElevatedButton', 'TextField', 'Slider', 'FilePicker']
        print("  核心组件状态:")
        for comp in core_components:
            status = "✅" if components.get(comp, False) else "❌"
            print(f"    {status} ft.{comp}")

        # 颜色系统
        print("\n【颜色系统】")
        colors = self.results["colors"]
        print(f"  ft.Colors 可用: {'✅' if colors.get('has_Colors') else '❌'}")
        if colors.get('has_Colors') and 'color_constants' in colors:
            const_count = len(colors['color_constants'])
            print(f"  颜色常量数量: {const_count}")
            if const_count > 0:
                print(f"  示例: {list(colors['color_constants'].keys())[:5]}")

        # 图标系统
        print("\n【图标系统】")
        icons = self.results["icons"]
        print(f"  ft.icons 可用: {'✅' if icons.get('has_icons') else '❌'}")
        if icons.get('icon_constants'):
            icon_count = len(icons['icon_constants'])
            print(f"  图标常量数量: {icon_count}")
            if icon_count > 0:
                print(f"  示例: {list(icons['icon_constants'].keys())[:5]}")
        else:
            print("  未发现图标常量（可能枚举方式需调整）")

        # 事件系统
        print("\n【事件系统】")
        events = self.results["events"]
        for ev, val in events.items():
            if isinstance(val, bool):
                print(f"  {'✅' if val else '❌'} {ev}")
            elif isinstance(val, list):
                print(f"  📌 {ev}: {len(val)} 个事件")
            else:
                print(f"  ? {ev}: {type(val)}")

        # 保存 JSON 报告
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        json_path = f"flet_api_report_{timestamp}.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        print(f"\n【文件保存】")
        print(f"  JSON 报告: {json_path}")

        print("\n" + "=" * 60)
        print("检测完成！")
        print("=" * 60)


# ----------------------------------------------------------------------
# GUI 部分（使用 tkinter，保持原样但可复用检测类）
# ----------------------------------------------------------------------
def run_gui():
    """启动 tkinter GUI 进行 Flet API 检测（无示例代码）"""
    import tkinter as tk
    from tkinter import ttk, scrolledtext, filedialog, messagebox
    import threading

    class FletAPIDetectorGUI:
        def __init__(self, root):
            self.root = root
            self.root.title("Flet API 检测工具")
            self.root.geometry("800x600")

            self.detector = None
            self.results = None

            # 顶部状态栏
            status_frame = ttk.Frame(root)
            status_frame.pack(fill=tk.X, padx=5, pady=5)

            self.status_label = ttk.Label(status_frame, text="就绪")
            self.status_label.pack(side=tk.LEFT)

            # 检测结果文本框
            self.result_text = scrolledtext.ScrolledText(root, wrap=tk.WORD, font=("Consolas", 10))
            self.result_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

            # 底部按钮
            btn_frame = ttk.Frame(root)
            btn_frame.pack(fill=tk.X, padx=5, pady=5)

            self.detect_btn = ttk.Button(btn_frame, text="开始检测", command=self.start_detection)
            self.detect_btn.pack(side=tk.LEFT, padx=5)

            self.save_btn = ttk.Button(btn_frame, text="保存 JSON 报告", command=self.save_report, state=tk.DISABLED)
            self.save_btn.pack(side=tk.LEFT, padx=5)

            self.exit_btn = ttk.Button(btn_frame, text="退出", command=root.destroy)
            self.exit_btn.pack(side=tk.RIGHT, padx=5)

            try:
                import flet
            except ImportError:
                self.result_text.insert(tk.END, "警告：未检测到 Flet 库。\n请先安装 Flet：pip install flet\n")
                self.status_label.config(text="Flet 未安装")
                self.detect_btn.config(state=tk.DISABLED)

        def start_detection(self):
            self.detect_btn.config(state=tk.DISABLED)
            self.save_btn.config(state=tk.DISABLED)
            self.status_label.config(text="检测中...")
            self.result_text.delete(1.0, tk.END)

            def detect():
                try:
                    detector = FletAPIDetector()
                    detector.run_all_detections()
                    self.results = detector.results
                    self.detector = detector
                    self.root.after(0, self.display_results)
                except Exception as e:
                    self.root.after(0, lambda: self.show_error(f"检测出错：{str(e)}"))

            threading.Thread(target=detect, daemon=True).start()

        def display_results(self):
            if not self.results:
                return

            lines = []
            lines.append("=" * 60)
            lines.append("FLET API 检测报告")
            lines.append("=" * 60)

            # 版本信息
            lines.append("\n【版本信息】")
            for k, v in self.results["flet_info"]["version"].items():
                if isinstance(v, str):
                    lines.append(f"  {k}: {v}")
                else:
                    lines.append(f"  {k}: {str(v)[:100]}")
            lines.append(f"\n  版本字符串: {self.results['flet_info'].get('version_string', 'unknown')}")
            lines.append(f"  API 风格: {self.results['flet_info'].get('api_style', 'unknown')}")
            lines.append(f"  颜色风格: {self.results['flet_info'].get('color_style', 'unknown')}")
            lines.append(f"  图标风格: {self.results['flet_info'].get('icon_style', 'unknown')}")

            # 组件统计
            components = self.results["components"]
            lines.append(f"\n【组件统计】总共检测到 {len(components)} 个组件")
            core_components = ['AppBar', 'Container', 'Row', 'Column', 'Text',
                               'ElevatedButton', 'TextField', 'Slider', 'FilePicker']
            lines.append("  核心组件状态:")
            for comp in core_components:
                status = "✅" if components.get(comp, False) else "❌"
                lines.append(f"    {status} ft.{comp}")

            # 颜色系统
            colors = self.results["colors"]
            lines.append("\n【颜色系统】")
            lines.append(f"  ft.Colors 可用: {'✅' if colors.get('has_Colors') else '❌'}")
            if colors.get('has_Colors') and 'color_constants' in colors:
                const_count = len(colors['color_constants'])
                lines.append(f"  颜色常量数量: {const_count}")
                if const_count > 0:
                    lines.append(f"  示例: {list(colors['color_constants'].keys())[:5]}")

            # 图标系统
            icons = self.results["icons"]
            lines.append("\n【图标系统】")
            lines.append(f"  ft.icons 可用: {'✅' if icons.get('has_icons') else '❌'}")
            if icons.get('icon_constants'):
                icon_count = len(icons['icon_constants'])
                lines.append(f"  图标常量数量: {icon_count}")
                if icon_count > 0:
                    lines.append(f"  示例: {list(icons['icon_constants'].keys())[:5]}")
            else:
                lines.append("  未发现图标常量（可能枚举方式需调整）")

            # 事件系统
            events = self.results["events"]
            lines.append("\n【事件系统】")
            for ev, val in events.items():
                if isinstance(val, bool):
                    lines.append(f"  {'✅' if val else '❌'} {ev}")
                elif isinstance(val, list):
                    lines.append(f"  📌 {ev}: {len(val)} 个事件")
                else:
                    lines.append(f"  ? {ev}: {type(val)}")

            self.result_text.insert(tk.END, "\n".join(lines))
            self.status_label.config(text="检测完成")
            self.save_btn.config(state=tk.NORMAL)
            self.detect_btn.config(state=tk.NORMAL)

        def show_error(self, msg):
            self.result_text.insert(tk.END, f"错误：{msg}\n")
            self.status_label.config(text="检测失败")
            self.detect_btn.config(state=tk.NORMAL)

        def save_report(self):
            if not self.results:
                return

            dir_path = filedialog.askdirectory(title="选择保存目录")
            if not dir_path:
                return

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            json_path = os.path.join(dir_path, f"flet_api_report_{timestamp}.json")

            try:
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(self.results, f, indent=2, ensure_ascii=False)
                messagebox.showinfo("保存成功", f"JSON 报告已保存至：\n{json_path}")
            except Exception as e:
                messagebox.showerror("保存失败", f"保存时出错：{str(e)}")

    root = tk.Tk()
    app = FletAPIDetectorGUI(root)
    root.mainloop()


# ----------------------------------------------------------------------
# 主入口
# ----------------------------------------------------------------------
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Flet API 检测工具')
    parser.add_argument('--gui', action='store_true', help='启动 GUI 模式（使用 tkinter）')
    parser.add_argument('--json', action='store_true', help='只输出 JSON 报告（标准输出）')
    args = parser.parse_args()

    if args.gui:
        run_gui()
    else:
        detector = FletAPIDetector()
        detector.run_all_detections()
        if args.json:
            print(json.dumps(detector.results, indent=2, ensure_ascii=False))
        else:
            detector.print_report()