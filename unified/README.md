# 集合 13 本地研发

本目录公开制备工具、探针、测试和说明。导出的源码、补丁及制品仅限本轮本地研发，禁止外发。保留 Tyler Carlson 的 MIT 许可与版权，源码来自 5301edbc689a9696bdd7c396452669434e75989a。生产 C# 源码不改，工程限定 net10.0，改用独立包名和版本，将官方引擎范围替换为唯一精确的 Du.AutoMapper 16.2 引擎引用，使用原强名，嵌入源文件。默认 11 线不变。

先核准引擎实包、API 和行为，再运行 `python3 -B "$repo/unified/prepare.py" "$new" "$version" "$engine" "$approved_sha256"`。SDK 10.0.405 对导出的 src/AutoMapper.Collection/AutoMapper.Collection.csproj 执行 restore 和 pack -c Release --no-restore。使用空缓存、只含已验引擎及核准依赖的离线源。另从空缓存仅直接安装集合实包，核对引擎包摘要、编译和运行时 DLL 身份。Program.cs 用两个参数依次接收引擎、集合 DLL 的 SHA-256，验证按键增删改与实例保留。与官方 13.0.0 同目标比对 API，实物变化时另定版本。
