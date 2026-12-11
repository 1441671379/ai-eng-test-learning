# 安装时报 Temp\is-xxxx.tmp 拒绝访问

如果提示“安装程序无法创建目录”，失败路径位于临时目录中的 `is-xxxx.tmp`，安装器是在解压自身启动文件时被拒绝访问。这发生在应用与语音模型启动之前；仅凭这条消息，尚不能区分目录权限异常、安全策略或安全软件拦截。

## 使用备用安装入口

1. 下载 [EnglishLearning-0.3.1-Installer-TempFix.zip](https://github.com/1441671379/ai-eng-test-learning/releases/download/v0.3.1/EnglishLearning-0.3.1-Installer-TempFix.zip)。这是可选的小型安装入口，仍需要原来的三个安装 ZIP 已完整解压。
2. 把小包内文件解压到**原安装文件夹最外层**，与旧的 `EnglishLearning-0.3.1-Windows-x64-Setup.exe` 放在一起。
3. 双击新文件 `EnglishLearning-0.3.1-Windows-x64-Setup-TempFix.exe`。原来的 `files`、`prerequisites` 子目录和两个 `.bin` 文件继续使用。

```text
原安装文件夹/
  EnglishLearning-0.3.1-Windows-x64-Setup.exe
  EnglishLearning-0.3.1-Windows-x64-Setup-TempFix.exe   ← 本次使用
  files/
    EnglishLearning-0.3.1-Windows-x64-Setup.exe
    EnglishLearning-0.3.1-Windows-x64-Setup-1.bin
    EnglishLearning-0.3.1-Windows-x64-Setup-2.bin
  prerequisites/
    vc_redist.x64.exe
```

新入口会在 `%LOCALAPPDATA%\EnglishLearningSetup\run-...` 中创建独立目录，实际验证子目录创建与文件读写，再将此目录作为核心安装进程的 `TEMP` 和 `TMP`。它会保留 `bootstrap.log` 与 `setup.log`，方便定位失败原因。

设置只对本次安装进程生效，不会永久修改系统环境变量、目录 ACL、安全软件设置或学习数据。微软运行库缺失时，仍按原流程展示它的安装向导与必要的管理员授权。本入口仍未数字签名；如系统明确拦截，请保留完整提示，不要关闭安全软件。

**无需重下载两个大数据包；应用本体仍为 v0.3.1。** 这不是针对所有“拒绝访问”的通用修复。若新目录也无法写入，或者系统阻止安装器运行，仍需根据完整错误与当地安全策略处理。

## 测试范围与反馈

本地测试在隔离目录中用 NTFS ACL 实际拒绝目录创建，验证新的临时目录可供真实 Inno 安装引擎解压初始化，并覆盖中文、空格及特殊字符路径；测试在真正安装应用之前退出，未覆盖每台用户电脑的安全策略。

若仍失败，在资源管理器地址栏输入 `%LOCALAPPDATA%\EnglishLearningSetup`，打开最近的 `run-...` 文件夹，保留完整报错及 `bootstrap.log`、`setup.log`（若已生成）。分享前检查个人路径等信息；不要附带 API Key 或个人学习数据库。安装完成并退出安装器后，可自行删除对应的单次 `run-...` 目录。

发布页同时提供 ZIP 的 `.sha256` 校验文件，ZIP 内提供 EXE 的 `TEMP-FIX-SHA256SUMS.txt`，不会覆盖原安装包的校验文件。

开发参考：[Inno 的临时目录选择](https://jrsoftware.org/ishelp/topic_isxfunc_gettempdir.htm)、[Windows 的临时路径规则](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-gettemppathw)。

[返回安装说明](QUICKSTART.md)
