"""Explicit live connectivity test for configured PostgreSQL and S3.
Creates and removes a random small object, not a user file. May incur tiny S3 request charges.
"""
from . import core
import secrets
if core.MODE!='postgres' or core.STORE!='s3':raise SystemExit('Set DB_MODE=postgres and STORAGE_MODE=s3 before running this test.')
with core.tx() as c:assert core.one(c,'SELECT 1 AS ok')['ok']==1
print('PostgreSQL SELECT 1 passed.')
key='healthcheck-'+secrets.token_hex(20);payload=b'Unicloud connection check'
try:
 core.store_put(key,payload);assert core.store_get(key)==payload;print('S3 object upload and byte comparison passed.')
finally:core.store_delete(key)
print('S3 test object removed.')
