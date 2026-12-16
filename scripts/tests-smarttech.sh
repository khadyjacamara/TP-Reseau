#!/bin/sh
# A installer sur cli-linux dans /usr/local/bin/tests-smarttech
set -e
scp -q -o BatchMode=yes khadyja@srv.glsi.lan:smarttech/tests/lancer-tests.py /tmp/lancer-tests.py
python3 /tmp/lancer-tests.py
