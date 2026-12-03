#!/usr/bin/env python3
"""Publish a verified plugin ZIP, then update only its WordPress feed."""
import argparse
import base64
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path

REPOSITORY = 'grid-arendal/wordpress'
LEGACY_REPOSITORY = 'grid-arendal/grid-accessibility-toolbar'
PRODUCTS = {
    'widget': ('grid-accessibility-toolbar', 'v', 'widget-updates.json', 'updates.json'),
    'editorial': ('grid-editorial-tools', 'editorial-v', 'editorial-updates.json', 'updates.json'),
    'consent': ('grid-cookie-consent', 'consent-v', 'consent-updates.json', 'consent-updates.json'),
}


def gh(*arguments, payload=None):
    command = ['gh', *arguments]
    if payload is not None:
        command.extend(('--input', '-'))
    return subprocess.run(
        command, input=None if payload is None else json.dumps(payload),
        text=True, check=True, stdout=subprocess.PIPE,
    ).stdout


def api(endpoint, method='GET', payload=None):
    return json.loads(gh('api', '--method', method, endpoint, payload=payload))


def verified_asset(release, name, digest, url=None):
    assets = [asset for asset in release['assets'] if asset['name'] == name]
    return len(assets) == 1 and all((
        assets[0]['state'] == 'uploaded',
        url is None or assets[0]['browser_download_url'] == url,
        assets[0].get('digest') == 'sha256:' + digest,
    ))


def find_release(repo, tag):
    release = gh('api', f'repos/{repo}/releases', '--paginate', '--jq',
                 f'.[] | select(.tag_name == {json.dumps(tag)})')
    return json.loads(release) if release.strip() else None


def wait_for_release(read_release, ready):
    # A draft or uploaded asset can take a few seconds to appear in the API.
    for attempt in range(5):
        release = read_release()
        if release and ready(release):
            return release
        if attempt < 4:
            time.sleep(2)
    raise SystemExit('GitHub did not confirm the draft release or its assets in time.')


def current_feed(repo, feed):
    paths = api(f'repos/{repo}/contents?ref=main')
    if any(entry['path'] == feed for entry in paths):
        return api(f'repos/{repo}/contents/{feed}?ref=main')
    return None


def download(url):
    return subprocess.run(
        ['curl', '--silent', '--show-error', '--fail', '--location',
         '--proto', '=https', '--proto-redir', '=https', '--max-time', '60', url],
        check=True, stdout=subprocess.PIPE,
    ).stdout


def confirm_new_feed(feed, metadata):
    public_feed = 'https://raw.githubusercontent.com/' + REPOSITORY + '/main/' + feed
    if json.loads(download(public_feed)) != metadata:
        raise SystemExit(f'The public {feed} does not serve the matching migration release yet.')
    if hashlib.sha256(download(metadata['download_url'])).hexdigest() != metadata['sha256']:
        raise SystemExit('The public migration ZIP does not match the verified package.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--product', required=True, choices=PRODUCTS)
    parser.add_argument('--dist', required=True, type=Path)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--bridge', action='store_true',
                        help='Publish the same migration package through the original repository.')
    args = parser.parse_args()
    slug, tag_prefix, feed, metadata_file = PRODUCTS[args.product]
    metadata = json.loads((args.dist / metadata_file).read_text())
    version = metadata['version']
    if not re.fullmatch(r'\d+\.\d+\.\d+', version) or metadata['slug'] != slug:
        raise SystemExit('Package metadata does not match the selected product or a stable version.')
    if not re.fullmatch(r'[0-9a-f]{40}', args.commit):
        raise SystemExit('A full release commit SHA is required.')
    tag = tag_prefix + version
    asset_name = f'{slug}-{version}.zip'
    asset_path = args.dist / asset_name
    digest = hashlib.sha256(asset_path.read_bytes()).hexdigest()
    checksums = args.dist / 'SHA256SUMS.txt'
    if checksums.read_text().split() != [digest, asset_name]:
        raise SystemExit('Local checksum file does not match the release ZIP.')
    relative_url = f'/releases/download/{tag}/{asset_name}'
    if (metadata['sha256'] != digest
            or metadata['download_url'] != 'https://github.com/' + REPOSITORY + relative_url):
        raise SystemExit('Local release metadata and ZIP do not match.')

    repo = LEGACY_REPOSITORY if args.bridge else REPOSITORY
    if args.bridge:
        confirm_new_feed(feed, metadata)
        metadata['download_url'] = 'https://github.com/' + repo + relative_url
    settings = api(f'repos/{repo}')
    if settings['visibility'] != 'public' or settings['default_branch'] != 'main':
        raise SystemExit('WordPress updates require a public repository with a main default branch.')
    api(f'repos/{repo}/commits/{args.commit}')

    current = current_feed(repo, feed)
    if current:
        previous = json.loads(base64.b64decode(current['content']))
        previous_version = tuple(map(int, previous['version'].split('.')))
        next_version = tuple(map(int, version.split('.')))
        if previous_version > next_version or (previous_version == next_version and previous != metadata):
            raise SystemExit(f'Refusing to replace the existing {feed} at {previous["version"]}.')

    tags = api(f'repos/{repo}/git/matching-refs/tags/{tag}')
    tag_exists = any(ref['ref'] == 'refs/tags/' + tag for ref in tags)
    if tag_exists and api(f'repos/{repo}/commits/{tag}')['sha'] != args.commit:
        raise SystemExit(f'Release tag {tag} points to a different source commit.')

    release = find_release(repo, tag)
    if release is None:
        release = api(f'repos/{repo}/releases', 'POST', {
            'tag_name': tag,
            'target_commitish': args.commit,
            'name': f'{metadata["name"]} {version}',
            'body': (Path(slug) / 'RELEASE-NOTES.md').read_text(),
            'draft': True,
            'make_latest': 'false',
        })
        release = wait_for_release(lambda: find_release(repo, tag), lambda draft: draft['draft'])
    if release and release['draft'] and not release['prerelease']:
        if release['target_commitish'] != args.commit:
            raise SystemExit(f'Draft release {tag} points to a different source commit.')
        existing = {asset['name'] for asset in release['assets']}
        missing = [str(file) for file in (asset_path, checksums) if file.name not in existing]
        if missing:
            gh('release', 'upload', tag, *missing, '--repo', repo)
            release_endpoint = f'repos/{repo}/releases/{release["id"]}'
            release = wait_for_release(
                lambda: api(release_endpoint),
                lambda draft: {asset_name, checksums.name} <= {
                    asset['name'] for asset in draft['assets']
                    if asset['state'] == 'uploaded' and asset.get('digest')
                },
            )
    checksum_digest = hashlib.sha256(checksums.read_bytes()).hexdigest()
    if release is None or release['prerelease'] or not verified_asset(release, asset_name, digest):
        raise SystemExit(f'Release {tag} is missing a verified ZIP.')
    if not verified_asset(release, checksums.name, checksum_digest):
        raise SystemExit(f'Release {tag} is missing the verified checksum file.')

    if release['draft']:
        if not tag_exists:
            api(f'repos/{repo}/git/refs', 'POST', {'ref': 'refs/tags/' + tag, 'sha': args.commit})
        release = api(f'repos/{repo}/releases/{release["id"]}', 'PATCH', {
            'draft': False, 'tag_name': tag, 'target_commitish': args.commit, 'make_latest': 'false',
        })

    checksum_url = f'https://github.com/{repo}/releases/download/{tag}/{checksums.name}'
    if (release['tag_name'] != tag or release['draft'] or release['prerelease']
            or not verified_asset(release, asset_name, digest, metadata['download_url'])
            or not verified_asset(release, checksums.name, checksum_digest, checksum_url)):
        raise SystemExit(f'Release {tag} is not stable and published.')

    target = api(f'repos/{repo}/commits/{tag}')
    if target['sha'] != args.commit:
        raise SystemExit(f'Release tag {tag} points to a different source commit.')

    if current and previous == metadata:
        print(f'{feed} already serves the verified {tag} package in {repo}.')
        return
    content = (json.dumps(metadata, indent=2) + '\n').encode()
    payload = {
        'message': f'Publish {slug} update feed {version}',
        'branch': 'main',
        'content': base64.b64encode(content).decode(),
    }
    if current:
        payload['sha'] = current['sha']
    api(f'repos/{repo}/contents/{feed}', 'PUT', payload)
    print(f'Published {tag} and updated {feed} in {repo}.')


if __name__ == '__main__':
    try:
        main()
    except SystemExit as error:
        if isinstance(error.code, str):
            print(f'::error::{error.code}', flush=True)
        raise
