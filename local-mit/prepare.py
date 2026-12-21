"""从 11 系列原工程和签后 14.0.2 制备本地集合候选。"""
import argparse
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BASE = '0d1a673b69b946f6faf5c9d9854da5333c227d5a'
REPO = 'https://github.com/dusdong/AutoMapper.Collection.git'
SDK = '10.0.405'
ENGINE = 'Du.AutoMapper'
COLLECTION = 'Du.AutoMapper.Collection'
ENGINE_VERSION = '14.0.2'
ENGINE_FILE = 'Du.AutoMapper.14.0.2.nupkg'
PROJECT = 'src/AutoMapper.Collection/AutoMapper.Collection.csproj'
SOURCE = 'https://api.nuget.org/v3/index.json'
# 限定 SDK 及 net8.0 引用包，重新核定依赖时同步更新。
ARCHIVES = {
    'du.automapper.14.0.2.nupkg': '1eed2eb884ebbb4885874ff48511b86b5e729c1be17257c2dfcb87e90d63a180',
    'microsoft.aspnetcore.app.ref.8.0.34.nupkg': '2deadd234f1a00ed1aaa16c50a10b96484d86f524b1c150015ff1b86b310f965',
    'microsoft.netcore.app.ref.8.0.34.nupkg': 'accb7df24a176a7f0489ecaaa000bd8c70d535401d6d1af226212792875ec74a',
    'microsoft.extensions.options.8.0.0.nupkg': '9f69b82527a040a51394eb0a2d95141c728cabddba789d30f4df46f88dc5a05c',
    'microsoft.extensions.primitives.8.0.0.nupkg': '154f2a8f70d1f1b0dd73573e59e199c7f3c265eaaa9ddc1e64cf5ea5ca578d2a',
    'microsoft.extensions.dependencyinjection.abstractions.8.0.0.nupkg':
        'ef92b31065a36d110b7332690a226e6fe96d35430c6f3e40ff529053ee5d80ff',
}
SYMBOL = '619be59de3c8f5ebade7ed6baee4e1358f9a5b438ae51b8c85b109676f6e8de9'
PDB = 'fff1f3b8265ee1553034ff40aab19d5269d29cc004d66069c5fb25f0716ce603'


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', '-C', ROOT, *args])


def validate_version(version):
    match = re.fullmatch(r'11\.0\.2-preview\.local\.([0-9]{8})\.[1-9][0-9]*', version)
    check(match, '需要 11.0.2-preview.local.YYYYMMDD.N')
    datetime.strptime(match[1], '%Y%m%d')


def inputs():
    check(git('branch', '--show-current').strip() == b'maintenance/v11', '分支不符')
    for flag in ([], ['--push']):
        check(git('remote', 'get-url', *flag, '--all', 'origin').decode().splitlines() == [REPO], '来源不符')
    check(git('diff', '--name-only', 'HEAD') == git('diff', '--cached', '--name-only') == b'', '工作树有差异')
    tools = ['local-mit/' + name for name in ('prepare.py', 'README.md', 'test_prepare.py')]
    extra = git('ls-files', '--others', '--exclude-standard').decode().splitlines()
    check(set(extra) <= set(tools + ['.DS_Store']), '出现额外未跟踪文件')
    commit, tree = git('rev-parse', 'HEAD', 'HEAD^{tree}').decode().splitlines()
    check(not git('diff', '--name-only', BASE, commit, '--', '.', ':(exclude)local-mit'), '生产基线不符')
    paths = git('ls-tree', '-r', '--name-only', BASE, 'src/AutoMapper.Collection', 'src/Key.snk',
                'Directory.Build.props', 'version.props', 'icon.png', 'LICENSE', 'README.package.md')
    files = {}
    for name in paths.decode().splitlines() + tools:
        path = ROOT / name
        check(not path.is_symlink() and path.is_file(), f'输入缺失或链接 {name}')
        if name not in extra:
            check(path.read_bytes() == git('show', commit + ':' + name), f'工作树字节不符 {name}')
        files[name] = digest(path)
    return dict(repository=REPO, commit=commit, tree=tree, branch='maintenance/v11',
                untracked=sorted(set(extra) & set(tools)), files=files)


def copy_checked(path, target, expected):
    data = path.read_bytes()
    check(not path.is_symlink() and sha256(data).hexdigest() == expected, f'输入摘要不符 {path}')
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as stream:
        stream.write(data)


def restore_graph(out, external=SOURCE):
    assets = out / Path(PROJECT).parent / 'obj/project.assets.json'
    graph = json.loads(assets.read_bytes())
    cache = out / 'packages'
    feed = str(out / 'feed')
    check([Path(p) for p in graph['packageFolders']] == [cache] and
          set(graph['project']['restore']['sources']) == {feed, external}, '还原源或缓存不符')
    direct = graph['project']['frameworks']['net8.0']['dependencies']
    check(direct == {ENGINE: {'target': 'Package', 'version': '[14.0.2, 14.0.2]'}}, '引擎直连不符')
    nodes = graph['targets']['net8.0']
    check(set(nodes) == set(graph['libraries']) == {
        'Du.AutoMapper/14.0.2', 'Microsoft.Extensions.Options/8.0.0',
        'Microsoft.Extensions.Primitives/8.0.0', 'Microsoft.Extensions.DependencyInjection.Abstractions/8.0.0'
    } and all(n['type'] == 'package' for n in nodes.values()), '还原闭包不符')
    archives = {}
    for path in cache.glob('*/*/*.nupkg'):
        origin = json.loads(path.with_name('.nupkg.metadata').read_bytes())['source']
        expected = feed if path.name == ENGINE_FILE.lower() else external
        check(origin == expected and path.name not in archives, f'归档来源不符 {path}')
        archives[path.name] = digest(path)
        check(archives[path.name] == ARCHIVES.get(path.name), f'还原归档摘要不符 {path}')
        with ZipFile(path) as package:
            for name in package.namelist():
                if name.endswith(('.dll', '.props', '.targets')):
                    check(package.read(name) == (path.parent / name).read_bytes(), f'还原资产不符 {name}')
    check(set(archives) == set(ARCHIVES), '缺少还原归档')
    return dict(assets=digest(assets), archives=archives)


def artifact(out, path):
    return dict(path=str(path.relative_to(out)), sha256=digest(path))


def record(out, name, version, source):
    main = out / 'feed' / f'{name}.{version}.nupkg'
    symbols = out / 'symbols' / f'{name}.{version}.snupkg'
    item = dict(version=version, source=source, target='net8.0', nupkg=artifact(out, main),
                snupkg=artifact(out, symbols))
    stem = name.removeprefix('Du.')
    for path, ext in ((main, 'dll'), (symbols, 'pdb')):
        with ZipFile(path) as z:
            member = f'lib/net8.0/{stem}.{ext}'
            expected = {member}
            if name == ENGINE and ext == 'dll':
                expected.add('lib/net8.0/AutoMapper.xml')
            check(len(set(z.namelist())) == len(z.namelist()) and
                  {n for n in z.namelist() if n.startswith('lib/')} == expected, f'包成员不符 {path}')
            meta = ET.fromstring(z.read(name + '.nuspec')).find('{*}metadata')
            check(meta.findtext('{*}id') == name and meta.findtext('{*}version') == version and
                  meta.find('{*}repository').get('commit') == source['commit'] and
                  meta.find('{*}repository').get('url') == source['repository'], f'包身份不符 {path}')
            if name == COLLECTION and source.get('purpose') == INTERNAL:
                check(meta.find('{*}icon') is None and 'icon.png' not in z.namelist(), '内部候选不包含图标')
                if ext == 'dll':
                    check(z.read('README.md').decode() == candidate_readme(
                        (out / 'README.package.md').read_text(), version, INTERNAL), '内部用途不符')
            if ext == 'dll':
                groups = meta.findall('{*}dependencies/{*}group')
                check(len(groups) == 1 and groups[0].get('targetFramework') == 'net8.0' and
                      len(groups[0]) == 1, f'依赖组不符 {path}')
                dep = groups[0][0]
                item['dependencies'] = {dep.get('id'): dep.get('version')}
                if name == COLLECTION:
                    check(item['dependencies'] == {ENGINE: '[14.0.2]'} and
                          meta.findtext('{*}authors') == 'Tyler Carlson' and meta.findtext('{*}license') == 'MIT'
                          and z.read('LICENSE') == (out / 'LICENSE').read_bytes()
                          and z.read('README.md') == (out / 'README.md').read_bytes(), '集合依赖或说明不符')
            dest = out / ext / (stem + '.' + ext)
            dest.parent.mkdir(exist_ok=True)
            data = z.read(member)
            check(str(out).encode() not in data, f'泄漏本机路径 {member}')
            if name == COLLECTION:
                check(data == (out / Path(PROJECT).parent / 'bin/Release/net8.0' / dest.name).read_bytes(),
                      f'构建输出与包不符 {member}')
            elif ext == 'pdb':
                check(sha256(data).hexdigest() == PDB, '签后引擎对应的 PDB 不符')
            with dest.open('xb') as f:
                f.write(data)
            item[ext] = dict(**artifact(out, dest), member=member)
    return item


INTERNAL = 'internal-production'


def candidate_readme(template, version, purpose):
    check(purpose in (None, INTERNAL), '未知候选用途')
    readme = template.replace('14.0.0', ENGINE_VERSION).replace('11.0.0', version)
    if purpose is None:
        return readme + '\n本地候选，仅供隔离验证。维护基于 MIT v11.0.0，保留原映射实现。\n'
    # 内部制备不指向公开安装入口，保留上游署名与许可说明。
    notice = readme[readme.index('AutoMapper.Collection 由 Tyler Carlson'):]
    return (f'# Du.AutoMapper.Collection {version}\n\n'
            '内部生产候选，精确依赖 Du.AutoMapper [14.0.2]。维护基于 MIT v11.0.0，保留原映射实现。\n\n'
            '本次内部流程仅涵盖同一主体自有系统的内部构建、部署、备份与恢复，未授权外发或跨主体交付。'
            '该流程范围不改变 MIT 许可授予的权利，保留上游版权声明和完整许可文本。\n\n' + notice)


def prepare(out, version, engine, symbols, *, purpose=None, microsoft_feed=None):
    validate_version(version)
    plan = inputs()
    check(engine.name == ENGINE_FILE and symbols.name == 'Du.AutoMapper.14.0.2.snupkg', '引擎版本不符')
    check(not out.is_relative_to(ROOT), '输出必须位于仓库外')
    out.mkdir()
    copy_checked(engine, out / 'feed' / engine.name, ARCHIVES[ENGINE_FILE.lower()])
    copy_checked(symbols, out / 'symbols' / symbols.name, SYMBOL)
    for name, expected in plan['files'].items():
        copy_checked(ROOT / name, out / name, expected)
    readme = candidate_readme((out / 'README.package.md').read_text(), version, purpose)
    (out / 'README.md').write_text(readme)
    # 导出目录没有 Git 元数据，明确传入版本。内部候选不打包图标。
    omit_icon = '<None Remove="../../icon.png"/>' if purpose else ''
    (out / 'Directory.Build.targets').write_text(
        f'<Project><ItemGroup><PackageReference Remove="MinVer"/>{omit_icon}</ItemGroup></Project>\n')
    external = SOURCE
    if microsoft_feed is not None:
        for name, expected in ARCHIVES.items():
            if name.startswith('microsoft.'):
                copy_checked(microsoft_feed / name, out / 'external' / name, expected)
        external = str(out / 'external')
    write(out / 'global.json', dict(sdk=dict(version=SDK, rollForward='disable')))
    (out / 'NuGet.Config').write_text(f"""<configuration>
<packageSources><clear/><add key="signed" value="./feed"/><add key="public" value="{SOURCE if microsoft_feed is None else './external'}"/></packageSources>
<packageSourceMapping>
 <packageSource key="signed"><package pattern="Du.AutoMapper"/></packageSource>
 <packageSource key="public"><package pattern="Microsoft.*"/></packageSource>
</packageSourceMapping>
<fallbackPackageFolders><clear/></fallbackPackageFolders></configuration>""")
    plan['generated'] = {p: digest(out / p) for p in ('global.json', 'Directory.Build.targets', 'NuGet.Config', 'README.md')}
    write(out / 'inputs.json', plan)
    env = {k: os.environ[k] for k in ('PATH', 'LANG', 'LC_ALL') if k in os.environ}
    env.update(HOME=str(out / 'home'), TMPDIR=str(out / 'tmp'), DOTNET_CLI_HOME=str(out / 'home'),
               DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_NOLOGO='1', MSBUILDDISABLENODEREUSE='1',
               DOTNET_NUGET_SIGNATURE_VERIFICATION='true', NUGET_PACKAGES=str(out / 'packages'),
               NUGET_SCRATCH=str(out / 'scratch'), NUGET_HTTP_CACHE_PATH=str(out / 'http'))
    (out / 'tmp').mkdir()

    def run(label, *args):
        with (out / (label + '.log')).open('x') as log:
            cmd = ['dotnet', *args]
            result = subprocess.run(cmd, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT)
            with (out / 'commands.jsonl').open('a') as history:
                print(json.dumps(dict(cwd=str(out), command=cmd, exit=result.returncode)), file=history)
            result.check_returncode()

    properties = ['--disable-build-servers', '-p:Configuration=Release', '-p:UseSharedCompilation=false',
                  '-p:DuR3CollectionCandidate=true', '-p:DuR3CollectionEngineVersion=14.0.2',
                  '-p:DuR4Pack=true', '-p:DuR4Readme=' + str(out / 'README.md'), '-p:Version=' + version,
                  '-p:AssemblyVersion=11.0.0.0', '-p:RepositoryCommit=' + plan['commit'],
                  '-p:EmbedAllSources=true', '-p:EnableSourceControlManagerQueries=false', '-p:EnableSourceLink=false',
                  '-p:PathMap=' + str(out) + '=/_', '-p:DeterministicSourcePaths=false']
    usage = {}
    if purpose:
        properties.append('-p:PackageIcon=')
        usage['purpose'] = purpose
    run('sdk', '--info')
    run('signature', 'nuget', 'verify', '--all', str(out / 'feed' / engine.name))
    run('restore', 'restore', PROJECT, '--configfile', 'NuGet.Config', '--no-http-cache', *properties)
    graph = restore_graph(out, external)
    run('build', 'build', PROJECT, '--no-restore', *properties)
    run('pack', 'pack', PROJECT, '--no-restore', '--no-build', '--output', 'packed', *properties)
    for extension, folder in [('nupkg', 'feed'), ('snupkg', 'symbols')]:
        path = out / 'packed' / f'{COLLECTION}.{version}.{extension}'
        path.rename(out / folder / path.name)
    packages = {
        ENGINE: record(out, ENGINE, ENGINE_VERSION, dict(
            mode='signed-nuget', publicRelease=True, tfm='net8.0', sdk='10.0.404',
            commit='c83883c944a898cbaca4a86f1da5a9312dbadddf', tree='4a2272b0066b30acd445efd52936854db54bd27b',
            repository='https://github.com/dusdong/AutoMapper.git', branch='maintenance/v14', source=SOURCE)),
        COLLECTION: record(out, COLLECTION, version, dict(
            mode='local-only', **usage, publicRelease=False, tfm='net8.0', sdk=SDK,
            **{k: plan[k] for k in ('repository', 'commit', 'tree', 'branch', 'untracked')}))
    }
    check(packages[ENGINE]['nupkg']['sha256'] == ARCHIVES[ENGINE_FILE.lower()] and
          packages[ENGINE]['snupkg']['sha256'] == SYMBOL, '签后包或符号归档漂移')
    check(inputs() == {k: v for k, v in plan.items() if k != 'generated'} and graph == restore_graph(out, external),
          '制备期间来源或还原图漂移')
    for name, expected in (plan['files'] | plan['generated']).items():
        check(digest(out / name) == expected, f'导出输入漂移 {name}')
    manifest = out / 'manifest.json'
    write(manifest, dict(source=dict(mode='local-only', tfm='net8.0', sdk=SDK, publicRelease=False, **usage),
                         inputs=artifact(out, out / 'inputs.json'), restore=graph, packages=packages))
    print(digest(manifest), manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('version')
    parser.add_argument('engine', type=Path)
    parser.add_argument('symbols', type=Path)
    parser.add_argument('--purpose', choices=[INTERNAL])
    parser.add_argument('--microsoft-feed', type=Path, help='已核定的 Microsoft 归档平铺目录')
    args = parser.parse_args()
    prepare(args.output.resolve(), args.version, args.engine, args.symbols,
            purpose=args.purpose, microsoft_feed=args.microsoft_feed)
