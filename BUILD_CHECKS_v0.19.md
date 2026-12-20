# v0.19 验证记录（2026-11-07）

基于当前保存的 v0.18 工程添加 BLE MIDI 输入。包名 com.junliang.midibridge；versionCode19/versionName0.19.0；minSdk26/targetSdk32/compileSdk35。

- 实际运行 scripts/build-manual.sh（JDK21 javac，Java8字节码、官方Android API35及build-tools35），资源编译、D8、zipalign、apksigner v2/v3验证均通过。
- 与原 v0.18 APK 核对签名证书 SHA256 相同：b8c494ec7d987ccc647726ed8204058b4cf88e3809cff34e3aa1bb1f4f17ccf6。
- scripts/check-core.sh 的15组原有检查全部通过，包含 MIDI字节流、音高映射、21采样、混音、文件与触控时序及实时指针/复用规划检查。
- python3 scripts/check-midi-input.py 通过25项检查。使用生产 BridgeService/MidiParser/NoteMap 和可控平台/音频/触控替身，覆盖BLE打开、设备存活、分包/运行状态/实时时钟、两路音符分发、NoteOn0/NoteOff、断开清理、旧数据与旧打开回调、超时、空结果、无端口、端口占用、USB/BLE切换及服务停止。
- 21个WAV和3个WebP与v0.18逐字节相同。原有触控/音源生产代码未修改。BLE扫描/权限及Activity流程通过完整Android编译和代码检查，未进行真机UI测试。

当前无Android真机或模拟器。上述检查不包含无线电、系统MidiService/Binder、真实音频输出、安装/权限弹窗、系统省电管理或原神。用户此前验证的是独立诊断APP；更新版仍需在Android12平板与Android16手机实际测试。后台连接/延迟以及原神映射效果尚未实测。未重新运行未改动的AOSP手势集成测试；v0.18记录保留于BUILD_CHECKS_v0.18.md。

APK SHA256：0587e18f0891e02feb581a52ef074a07dcfa27967fb7a817cecf43ec66433027
