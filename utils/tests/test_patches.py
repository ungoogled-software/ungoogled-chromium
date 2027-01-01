# -*- coding: UTF-8 -*-

# Copyright (c) 2020 The ungoogled-chromium Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

from pathlib import Path
import os
import shutil

import pytest

from .. import patches


def test_find_and_check_patch():
    assert isinstance(patches.find_and_check_patch(), Path)

    with pytest.raises(ValueError):
        patches.find_and_check_patch(patch_bin_path=Path('/this/should/not/exist'))

    with pytest.raises(RuntimeError):
        # Use command "false" to return non-zero exit code
        patches.find_and_check_patch(patch_bin_path=Path('/bin/false'))


def test_patch_from_which():
    # We assume GNU patch is already installed to PATH
    assert patches._find_patch_from_which()


def test_patch_from_env():
    os.environ['PATCH_BIN'] = 'patch'
    assert patches._find_patch_from_env() == Path(shutil.which('patch'))

    os.environ['PATCH_BIN'] = shutil.which('patch')
    assert patches._find_patch_from_env() == Path(shutil.which('patch'))

    del os.environ['PATCH_BIN']
    assert patches._find_patch_from_env() is None


def _make_patches_dir(path, patch_names):
    for patch_name in patch_names:
        (path / patch_name).parent.mkdir(parents=True, exist_ok=True)
        (path / patch_name).write_text(f'{path.name}: {patch_name}\n')
    (path / 'series').write_text('\n'.join(patch_names) + '\n')


def test_merge_patches(tmp_path):
    _make_patches_dir(tmp_path / 'first', ['core/a.patch', 'core/b.patch'])
    _make_patches_dir(tmp_path / 'second', ['extra/c.patch'])

    patches.merge_patches([tmp_path / 'first', tmp_path / 'second'], tmp_path / 'merged')

    series = (tmp_path / 'merged' / 'series').read_text().splitlines()
    assert series == ['core/a.patch', 'core/b.patch', 'extra/c.patch']
    assert (tmp_path / 'merged' / 'core' / 'a.patch').read_text() == 'first: core/a.patch\n'
    assert (tmp_path / 'merged' / 'extra' / 'c.patch').read_text() == 'second: extra/c.patch\n'


def test_merge_patches_conflict_between_sources(tmp_path):
    _make_patches_dir(tmp_path / 'first', ['core/a.patch', 'core/b.patch'])
    _make_patches_dir(tmp_path / 'second', ['core/b.patch'])

    with pytest.raises(FileExistsError):
        patches.merge_patches([tmp_path / 'first', tmp_path / 'second'], tmp_path / 'merged')
