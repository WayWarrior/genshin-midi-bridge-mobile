# 原琴 MIDI 双路桥 · 移动端

[![Build Android APK](https://github.com/WayWarrior/genshin-midi-bridge-mobile/actions/workflows/android.yml/badge.svg)](https://github.com/WayWarrior/genshin-midi-bridge-mobile/actions/workflows/android.yml)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Android%208.0%2B%20%7C%20HarmonyOS%204.x-3ddc84.svg)](#兼容性)

> Genshin MIDI Bridge (Mobile) — 把 **USB / 蓝牙 BLE MIDI** 键盘、电钢琴接到**手机、平板**上，实时映射成《原神》21 键「风物之诗琴」的触控按键；同时支持导入 MIDI 文件自动演奏。当前版本 **0.20**。

**这是移动端工程（Android APK / 鸿蒙安卓兼容环境），不是电脑端方案。** 网上同类工程大多跑在 PC 上（模拟键盘、模拟点击），本项目直接跑在手机或平板本地，不经过电脑转发，因此没有「电脑中转」那一层延迟。

非官方工具，与米哈游 / 原神官方无关。已开源，源码可自行审查。

---

## 兼容性

| 项目 | 说明 |
| --- | --- |
| 设备类型 | **手机、平板都可以** |
| 系统 | Android 8.0（API 26）及以上；鸿蒙 4.x 的安卓兼容环境可以运行 |
| 已验证 | 鸿蒙 4 平板、一加 Ace6T（未装原神，但功能正常） |
| **未测试** | **鸿蒙 5.0 及以上没有测试，不知道能不能用**；其他品牌设备也未逐个验证 |
| MIDI 输入 | USB OTG / Type-C 转接头（平板只有 Type-C 时需转接头），或蓝牙 BLE MIDI（0.19 起支持） |
| 触控 | 需要开启系统「无障碍」服务，用于向游戏注入触控 |

跑不起来的设备，可以把源码交给别的模型/自己改一版再编译，见下方「从源码构建」。

## 它做了什么

- **双路输出**：同一份 MIDI 音符同时送给「内置本地音源」和「原神琴键触控」，本地采样先响、游戏声音后响，两路时间线来自同一个映射后的毫秒时钟。
- **21 键映射**：对应原神琴的 3×7 键位，内置 21 个 48 kHz 单声道 WAV 采样（C3–B5），不需要你逐个导入音色。
- **三点校准**：进琴界面后点悬浮球，按 C3 → B3 → C5 定位，自动推导整张琴的格子；也提供快速 3 点与 5 点核对。
- **按住保持**：实时键盘默认「按下保持触控、松开释放」，支持和弦与长音；另有 24 ms 短点按的兼容模式。
- **MIDI 文件自动演奏**：导入 `.mid` / `.midi`，选音轨、调外音处理、八度折回、BPM 覆盖、按原调转 C 调，然后点「开始演奏」，3 秒倒计时后自动弹。
- **游戏静音 / 开声**：原神没有对外音量接口，这套方案用「你录制的屏幕操作」重放：录一次「派蒙 → 设置 → 声音 → 拖滑条 → 返回 → 琴」，之后一键静音或一键开声。
- **悬浮球**：36 dp 小球，可拖动、记忆位置，点开是功能菜单。
- **诊断日志（0.20）**：自动在本机滚动记录映射尝试与失败原因，点悬浮球 →「诊断/绑定」→「分享日志」即可导出脱敏 TXT，方便反馈问题；不含键盘名称、蓝牙地址、音符或坐标。

## 工作原理（一句话版）

USB / BLE MIDI 事件 → 后台音源（AudioTrack 低延迟 PCM16）→ 本地发声；同一事件 → 触控计划器 → 无障碍 `GestureDescription` 注入原神琴键坐标。所以「本地听得见、游戏里在点」。没有网络权限，不读界面文本。

## 安装

1. 到 [Releases](../../releases) 下载最新 APK（`GenshinMidiBridge_v0.20.apk`；旧版为 `GenshinMidiBridge_Harmony4_v0.18.apk`）。
2. **先停止旧版音源，再直接覆盖安装，不要先卸载旧版**（0.2 起包名、无障碍组件、签名一致）。
3. 打开应用 → 「04 · 设置」→ 确认无障碍已开启。普通应用不能自己授予无障碍权限，必须手动开。
4. 0.18 及以上的新装设备：回应用 →「03 · 调音与声音」点「检测并启用触点复用（约 3 秒）」，通过后可在原神重新开启映射。**0.20 起不检测也能先用兼容长按**，检测失败仍可用兼容长按或短点按。
5. 权限：0.19 起支持蓝牙 MIDI，会申请附近的蓝牙设备权限（Android 12+ 为 `BLUETOOTH_SCAN` / `BLUETOOTH_CONNECT`，旧系统为蓝牙与位置权限）；不用蓝牙可拒绝。作为无障碍服务，若界面出现「授予受限设置 / 允许受限制的设置」需在系统设置里手动允许（ColorOS / 鸿蒙常见）。

鸿蒙重置无障碍状态后仍需手动重开。

## 快速上手（对应演示视频）

> 演示视频：<https://www.bilibili.com/video/BV1HfH76GEeU/>

1. **开无障碍**：进系统设置 → 无障碍 → 找到本应用打开。担心风险可以只信源码，功能就在这几个 Java 文件里。
2. **连键盘**：应用首页「01 · 连接小琴」→ 刷新 → 选中 USB 设备（平板只有 Type-C 就插个 OTG 转接头）→ 启动，右下角测试键能发声就通了。这时响的是内置本地音源。
3. **绑游戏**：点「诊断/绑定」，把前台包名绑成你装的原神（B 服、官服都行）。
4. **校准**：进原神琴界面 → 点悬浮球 → 选「稳健 3 点」→ 依次点 C3 中心、B3 中心、C5 中心 → 21 个绿圈对齐后保存。
5. **开映射**：悬浮球菜单点「开启映射」，这时按琴键游戏里就会跟着响了。
6. **消掉双声**：默认本地采样和游戏声音会先后响，游戏那路延迟更大，会听出「两个声音」。做法是录一套「游戏静音」：悬浮球 → 声音设置 → 游戏静音 → 全部重新录制 → 按 派蒙 / 设置 / 声音 / 拖滑条 / 关闭 / 返回（/ 点琴）走一遍 → 保存。之后点「游戏静音」就会重放这套操作。
7. **弹**：开映射后就是低延迟的本地声音了，游戏静音状态下不会打架；多键和弦可用。
8. **（可选）MIDI 演奏**：在「02 · MIDI文件」导入 `.mid`，保存演奏设置、先本地试听；然后悬浮球里把「本地音源静音」、确认游戏声音是开的，点「MIDI文件」→「从头开始」→「开始演奏」，3 秒后自动开始。

### 换成自己熟悉的调

原琴是 C 调，比如《我不曾忘记》是 A 调、差一个小三度。想让手指用熟悉的 A 调指法去弹，就把调**往反方向平移一个小三度**（视频里定成降 E 调）——在「02 · MIDI文件」里用「按 MIDI 原调自动转为 C 调」+「共同移调」两处配合完成，别重复转两次。

- **报告问题**：弹中间几个白键（C4 / D4 / E4），每个按下松开，出现异常后点悬浮球 →「诊断/绑定」→「分享日志」，把 TXT 和发生时间、USB 还是蓝牙、本地有无声音、游戏琴键是否亮起一起发出。也可在「04 · 设置」→「分享诊断日志（TXT）」。

## 构建

需要 JDK 17+ 与 Android SDK 35（Gradle 8.9 wrapper 已在仓库里；scripts/build-manual.sh 的验证环境为 JDK 21 + build-tools 35.0.0）：

```bash
./gradlew :app:testDebugUnitTest :app:assembleDebug
```

Windows 用 `gradlew.bat`。仓库还带这些离线验证路线（详见 [BUILD_CHECKS.md](BUILD_CHECKS.md)）：

- `scripts/build-manual.sh`：不依赖 Gradle 的 ECJ/javac + aapt2 + D8 + apksigner 构建流程。
- `scripts/check-core.sh`：纯 Java 回归 + 内置 WAV 校验。
- `python3 scripts/check-midi-input.py` / `python3 scripts/check-mapping.py` / `python3 scripts/check-log-share.py`：0.20 新增的 MIDI 输入、映射与日志分享检查。
- `scripts/check-aosp-reuse.sh`：AOSP 手势与注入器兼容性验证。

CI：`.github/workflows/android.yml` 会在 push / 手动触发时跑单测并产出 debug APK（Artifacts）。

## 目录结构

```
app/src/main/java/com/junliang/midibridge/
  BridgeService.java      MIDI（USB / BLE）分流与后台音源
  BleMidiScanner.java     蓝牙 BLE MIDI 扫描（0.19）
  BridgeLog.java / LogProvider.java / LogActions.java   本机诊断日志、导出 TXT（0.20）
  LiveMode.java           实时映射模式（短点按 / 兼容长按 / 复用）
  AudioEngine.java        PCM 输出、缓冲自适应、诊断
  AudioMixer.java         预分配混音
  FileAudioSequence.java  音频线程上的文件时序
  FileTapPlan.java        按完成序号推进的文件点击
  LivePointerBudget.java  实时持续触控的指针编号预算
  TouchService.java       悬浮球与触控注入
  GridCalibration.java    三点格子推导
  ForegroundResolver.java 前台判定
  GameMuteController.java 游戏静音 / 开声的录制与重放
app/src/main/assets/samples/   21 键 WAV 采样
tests/aosp-reuse/          AOSP Android 12 手势与注入器源码（Apache-2.0），用于离线兼容性验证
```

## 已知限制

- **鸿蒙 5.0 及以上未测试**，鸿蒙 4.x 验证过；其他设备不保证。
- 延迟「和自己手指直接点平板差不多」，不是零延迟；过快的曲子仍会受影响，游戏帧处理和系统回调都可能让触控慢于本地声音。
- 实时长按最多同时保持 **10 个** 不同琴键，超出的输入会被忽略（本地音源不受影响）。
- 游戏静音 / 开声靠录制的屏幕操作重放，**屏幕尺寸或界面布局变了要重录**，且不能验证游戏实际音量。
- 文件触控只提供「琴类短点按」（每次约 24 ms），按音符时值长按的路径因游戏崩溃反馈已停用。
- 应用没有网络权限；不读取、不保存界面文本，前台检测只取包名/窗口状态。

## 隐私与权限

需要的只有：无障碍（注入琴键触控、校准触点层、重放你录制的音量操作）、USB 设备访问、音频输出；0.19 起为蓝牙 MIDI 增加蓝牙扫描/连接权限（旧系统为蓝牙与位置权限）。没有网络权限，不上传任何数据。诊断日志只保存在本机，分享的 TXT 已脱敏，不记录键盘名称、蓝牙地址、原始音符、触控坐标或界面文本。

## 素材与版权

界面背景、图标来自自用设计稿，游戏内角色形象与采样音色的相关权利归米哈游所有；本仓库仅作学习与个人使用的同人工具分发，非商业用途。源码许可见下，素材不随许可授权。

## 许可

[Apache License 2.0](LICENSE)。`tests/aosp-reuse/` 下的 AOSP 源码遵循其自带 `LICENSE_APACHE_2_0.txt`。

## 版本历史

当前为 **v0.20**（映射修复与诊断日志，含 v0.19 的蓝牙 BLE MIDI）。0.1 → 0.20 的逐版改动、故障排查细节和回归测试结论都在 **[README_中文.md](README_中文.md)**（很长，基本是一份技术变更日志）。
