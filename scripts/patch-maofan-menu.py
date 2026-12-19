#!/usr/bin/env python3
from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text(encoding='utf8')
anchor = 'if (children.length == 0 || level > 1)'
sort = '''if (url === 'admin/vpn' || url === 'admin/services') {
        var lengthOf = function(item) {
            return Array.from(_(item.title).trim()).length;
        };
        children = children.slice().sort(function(a, b) {
            return lengthOf(a) - lengthOf(b);
        });
    }'''
if sort not in source:
    if source.count(anchor) != 1:
        raise SystemExit('Unexpected MaoFan main menu structure')
    path.write_text(source.replace(anchor, sort + '\n\n    ' + anchor), encoding='utf8')
