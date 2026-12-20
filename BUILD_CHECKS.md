# v0.20.0 验证记录 · 2026-12-12

基于 v0.19 BLE 源码。包名 com.junliang.midibridge，版本号 20，minSdk 26 / targetSdk 32 / compileSdk 35。使用 JDK 21、Java 8 字节码、SDK 35 与 build-tools 35.0.0。没有运行 Gradle 或 GitHub Actions。

## 对照复现

使用 v0.19 原始 TouchService.java 与 Config.java 编译字节码，替换 scripts/check-mapping.py 的被测实现。模拟前台为原神、已启动音源、当前屏幕尺寸与 21 键校准一致、长按及复用使用默认值、无验证记录。旧版实际返回 armed=false，并提示先检测复用。相同条件下新版本 armed=true，使用兼容长按，模拟接收一次起音和一次松键，计数为一次完成起音。对照只确定了能导致同样症状的代码条件；原始反馈没有开启瞬间的模式及实际回调，不能据此认定反馈者的唯一原因或 ColorOS 拦截。

## 实际完成

- bash scripts/build-manual.sh：通过。最终发布 APK 再验 apksigner v2/v3、zipalign -c 4、ZIP 逐项完整性、aapt2 包名/版本及提供器配置。与 v0.19 已发布 APK 比较，签名证书、6 个权限声明、21 个 WAV、3 个 WebP 均一致。LogProvider 未导出，临时授予读取权限。
- bash scripts/check-core.sh：通过原有 15 组回归及新增 40 项模式/日志检查。包含线程并发计数、前台标签脱敏、导出时强制写入、模拟进程重启、双文件轮换、中文完整性、清空待写与历史记录、重新记录。
- python3 scripts/check-midi-input.py：生产 BridgeService、MidiParser、NoteMap、BridgeLog 接口与 38 项检查通过。覆盖 USB、BLE、端口、断开、过期数据、超时、无障碍服务缺失、文件占用、音高过滤，以及 TXT 不含键盘名称或地址。
- python3 scripts/check-mapping.py：19 项生产 TouchService 字节码测试通过。涵盖未启动、未校准、前台不符、复用未验证时兼容长按、通过后复用、短点按、触控取消/拒绝/抛异常/无回调、超时后重新启动及旧回调隔离。使用模拟时钟和 Android 接口替身。
- python3 scripts/check-log-share.py：14 项生产 LogProvider 字节码测试通过。中文 TXT、文件名与大小查询、不同分享副本、只读打开、拒绝无关路径、数量上限与清空；未模拟 Android 具体分享接收应用。
- bash scripts/check-aosp-reuse.sh：102544 项 AOSP 源码集成断言通过，包括 72 包模拟检测、各 2000 次琶音及全音域换音、1000 次连续音程转换。

## 设备边界

没有 Android 模拟器或用户真机，以上测试不含 ART、系统真实注入、USB/蓝牙硬件、悬浮 UI、系统文件选择器、分享应用兼容性及游戏响应。前台包名表单同步、界面入口和回调接线通过代码检查与 SDK 编译。需要在反馈设备上复现后查看日志；系统回调完成不能证明游戏内琴键亮起或发声。

发布文件：GenshinMidiBridge_v0.20.apk（7,375,137 字节）
APK SHA256：88727163e8795932df187041d5c4a39044f1127ace57dd212034103aa49c6008
签名证书 SHA256：b8c494ec7d987ccc647726ed8204058b4cf88e3809cff34e3aa1bb1f4f17ccf6
