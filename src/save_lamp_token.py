"""Save a token obtained through an authorized Xiaomi integration, without echoing it."""
import getpass,json,os,re
from pathlib import Path
from ipaddress import IPv4Address
addr = IPv4Address(input('Lamp LAN IPv4 address: ').strip())
if not addr.is_private or addr.is_loopback or addr.is_unspecified or addr.is_reserved:
    raise SystemExit('Use a private LAN address.')
ip = str(addr)
token=getpass.getpass('设备 Token（输入不显示）：').strip()
if not re.fullmatch(r'[a-fA-F0-9]{32}',token):raise SystemExit('Token 格式错误，应为 32 位十六进制字符。')
path=Path(__file__).resolve().parents[1]/'config.local.json'
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w') as f:json.dump({'ip':ip,'token':token,'model':'yeelink.light.lamp22'},f)
os.chmod(path,0o600)
print('已保存到本地。运行 uv run python src/miot_lamp.py status 测试。')
