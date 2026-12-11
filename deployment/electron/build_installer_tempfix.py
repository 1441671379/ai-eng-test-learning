"""Publish a small replacement entry point for an existing offline installer."""
from pathlib import Path
import argparse
import json
import re
import zipfile
from installer_bootstrap import compile_launcher, digest

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--release', type=Path, default=HERE / 'dist/latest.json')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    release = json.loads(args.release.read_text(encoding='utf-8'))
    version = release['version']
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise ValueError('Expected a numeric release version')
    distribution = Path(release['output'])
    core = next(a for a in release['artifacts'] if a['file'] == release['coreInstaller'])
    runtime = next(a for a in release['artifacts'] if a['file'] == 'prerequisites/vc_redist.x64.exe')
    slices = [a for a in release['artifacts'] if a['file'].startswith('files/') and a['file'].endswith('.bin')]
    if not slices:
        raise ValueError('Missing Inno data slices')
    for item in [core, runtime, *slices]:
        file = (distribution / item['file']).resolve()
        if not file.is_relative_to(distribution.resolve()):
            raise ValueError('Invalid installer artifact path')
        if file.stat().st_size != item['bytes'] or digest(file) != item['sha256']:
            raise ValueError('Installer artifact does not match the original release: ' + item['file'])
    output = args.output or HERE / 'dist' / ('tempfix-' + version)
    output.mkdir(parents=True, exist_ok=False)
    exe = output / f'EnglishLearning-{version}-Windows-x64-Setup-TempFix.exe'
    report = HERE / 'installer-reports' / ('tempfix-' + version)
    compile_launcher(Path(core['file']).name, runtime['sha256'],
                     [Path(a['file']).name for a in slices], exe, report)
    checksums = output / 'TEMP-FIX-SHA256SUMS.txt'
    checksums.write_text(digest(exe) + '  ' + exe.name + '\n', encoding='utf-8')
    guide = output / 'TEMP-FIX-README.txt'
    guide.write_text(
        f'English Learning {version} - installer temporary-directory entry point\n\n'
        'For an access-denied error involving Temp\\is-xxxx.tmp.\n'
        'Extract this ZIP into the SAME folder as the existing outer Setup.exe.\n'
        'Keep the files and prerequisites subfolders and both original .bin files.\n'
        f'Run {exe.name} instead of the old outer Setup.exe.\n\n'
        'This entry point prepares a unique, write-tested temporary directory under\n'
        '%LOCALAPPDATA%\\EnglishLearningSetup\\run-... and passes it to the core installer.\n'
        'The original offline application and model data remain unchanged.\n'
        'No system-wide TEMP/TMP variables, ACLs or security settings are changed.\n'
        'The VC++ prerequisite may still ask for its normal administrator consent.\n'
        'bootstrap.log and setup.log are retained in the run directory for diagnosis.\n'
        'If Windows still denies execution or writing, keep the full error and review\n'
        'these logs before sharing them. A local test cannot guarantee all PCs.\n\n'
        '中文说明：\n'
        '将本压缩包解压到原安装文件夹最外层，与旧 Setup.exe 放在一起。\n'
        f'双击 {exe.name} 开始安装。仍需原来的 files、prerequisites 和两个 .bin 文件。\n'
        '本工具只调整这次安装的临时目录并记录日志，软件本体仍为原版本；无需重下载大数据包。\n'
        '不会永久修改 TEMP/TMP、目录权限、安全软件设置或学习数据。\n'
        '如果仍失败，请提供完整提示及本次 run 目录中的日志；分享前检查个人路径等信息。\n'
        '仅适用于原本支持的 Windows x64 系统。本入口仍是未数字签名的测试修复。\n',
        encoding='utf-8-sig')
    archive = output / f'EnglishLearning-{version}-Installer-TempFix.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as zipped:
        for file in [exe, checksums, guide]:
            zipped.write(file, file.name)
    with zipfile.ZipFile(archive) as zipped:
        if zipped.testzip() is not None:
            raise RuntimeError('Temp-fix ZIP integrity check failed')
    checksum = output / (archive.name + '.sha256')
    checksum.write_text(digest(archive) + '  ' + archive.name + '\n', encoding='utf-8')
    print(json.dumps({'zip': str(archive), 'checksum': str(checksum), 'bytes': archive.stat().st_size,
                      'exe': str(exe), 'sha256': digest(archive)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
