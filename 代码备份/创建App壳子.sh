#!/bin/bash
# ──────────────────────────────────────────
# 使用方法：
#   1. 修改下面两行
#   2. 在终端运行：bash 创建App壳子.sh
# ──────────────────────────────────────────

APP="你的应用名.app"                        # ← 改成你想要的 app 名字
PY="/完整路径/你的脚本.py"                  # ← 改成你的 .py 文件完整路径

# ──────────────────────────────────────────
# 以下不用改
# ──────────────────────────────────────────
mkdir -p "$APP/Contents/MacOS"

cat > "$APP/Contents/MacOS/launcher" << EOF
#!/bin/bash
exec /opt/anaconda3/bin/python3 "$PY"
EOF
chmod +x "$APP/Contents/MacOS/launcher"

cat > "$APP/Contents/Info.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>launcher</string>
    <key>CFBundleName</key>
    <string>$APP</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
EOF

echo ""
echo "✅ 完成！已生成：$APP"
echo "👉 第一次打开：右键 → 打开，之后直接双击即可"
