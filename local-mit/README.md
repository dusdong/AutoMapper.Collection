# 11 系列本地候选

默认仅供本地隔离验证。保留 MIT v11.0.0 的集合实现、强名称和 net8.0 资产，在导出副本通过原工程的 DuR3CollectionCandidate 选择精确依赖 Du.AutoMapper [14.0.2]。无 Git 的导出目录使用显式版本，不执行 MinVer。普通工程和 R3、R4、R5 入口保持原有语义。

从 maintenance/v11 执行，需要 Python 3.10+、SDK 10.0.405、可访问 nuget.org 的环境或已核定的本地 Microsoft 归档。先核本机版本未占用。N 使用正整数，重制换号和输出目录。准备 nuget.org 的签后主包和 [v10.5.5 冻结符号包](https://github.com/dusdong/du.aspnetboilerplate/releases/tag/v10.5.5)，分别设置 ENGINE 和 SYMBOLS。禁止替换为签前主包。OUT 指向仓库外尚不存在的隔离目录。

```sh
python3 -B local-mit/test_prepare.py -v
python3 -B local-mit/prepare.py "$OUT" "11.0.2-preview.local.$(date +%Y%m%d).1" "$ENGINE" "$SYMBOLS"
```

入口以 0d1a673b 的生产输入为基线，允许本目录三个文件作为新增工具，记录实际输入及未跟踪项。包的仓库提交仅标识原工程和编译源码，导出配置、工具及生成的包说明见 inputs.json。只接收终端成功输出摘要的 manifest.json，独立保存摘要，复核 feed、symbols、dll、pdb 下的文件。签后引擎使用原签后字节，集合是未发布的本地包。还需独立核对调试标识、源码、API 和消费行为。失败时保留命令与各阶段日志，继续沿用原组合。

## 显式内部生产候选

同一命令显式追加 `--purpose internal-production` 才选择内部用途。本次流程仅涵盖同一主体自有系统的内部构建、部署、备份与恢复，未授权发包、外发或跨主体交付。该范围不改变 MIT 许可授予的权利。完整保留上游署名与 LICENSE，内部候选省略图标。符号包和主包一同保管，保留主包中的许可与通知。

验收时同时检查 manifest.json 的 `source.purpose` 和 `packages["Du.AutoMapper.Collection"].source.purpose` 均为 `internal-production`，两处仍为 `mode=local-only`、`publicRelease=false`。核对主包 README.md 的用途和上游署名。默认预验清单没有 purpose，不能用于内部生产候选。两种用途不得共用版本号或目录。

可另加 `--microsoft-feed DIR` 指向以小写归档名平铺的目录。只复制 prepare.py 中锁定的五份 Microsoft 归档到独立还原源，校验摘要及实际还原来源。签后引擎和符号仍由原位置参数指定。
