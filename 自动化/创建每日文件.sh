#!/bin/bash

# ✏️ 修改这里：你想要创建文件夹的目标路径
TARGET_FOLDER="/Users/pp/Desktop/Internship/盈峰/审单行程汇总"

TODAY=$(date +"%Y-%m-%d")

mkdir -p "$TARGET_FOLDER"

for SUFFIX in "输入" "临时" "输出"; do
    FOLDER="$TARGET_FOLDER/${TODAY}_${SUFFIX}"
    if [ ! -d "$FOLDER" ]; then
        mkdir "$FOLDER"
    fi
done

#终端运行以下代码，执行该文件
#chmod +x /Users/pp/Desktop/Internship/盈峰/自动化/创建每日文件.sh
#bash /Users/pp/Desktop/Internship/盈峰/自动化/创建每日文件.sh


#终端运行创建临时定时任务的代码
#nano ~/Library/LaunchAgents/com.dailyfiles.create.plist

#在终端贴入
#<?xml version="1.0" encoding="UTF-8"?>
#<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
#  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
#<plist version="1.0">
#<dict>
#    <key>Label</key>
#    <string>com.dailyfiles.create</string>
#
#    <key>ProgramArguments</key>
#    <array>
#        <string>/bin/bash</string>
#        <string>/Users/pp/Desktop/Internship/盈峰/自动化/创建每日文件.sh</string>
#    </array>
#
#    <key>StartCalendarInterval</key>
#    <dict>
#        <key>Hour</key>
#        <integer>3</integer>
#        <key>Minute</key>
#        <integer>30</integer>
#    </dict>
#
#    <key>StandardOutPath</key>
#    <string>/tmp/dailyfiles.log</string>
#    <key>StandardErrorPath</key>
#    <string>/tmp/dailyfiles_error.log</string>
#</dict>
#</plist>
#Control + X → Y → Enter 保存

#激活任务
#launchctl load ~/Library/LaunchAgents/com.dailyfiles.create.plist