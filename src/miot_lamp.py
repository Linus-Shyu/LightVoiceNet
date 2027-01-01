"""Local MIoT control of yeelink.light.lamp22 using python-miio."""
import json
import socket
import types
import time
import miio.miioprotocol as miioprotocol
from pathlib import Path
from miio import Device

CONFIG=Path(__file__).resolve().parents[1]/'config.local.json'

class WifiSocket(socket.socket):
    def __init__(self, family=-1, type=-1, proto=-1, fileno=None):
        super().__init__(family, type, proto, fileno)
        if family == socket.AF_INET and type == socket.SOCK_DGRAM:
            try:
                self.setsockopt(socket.IPPROTO_IP, 25, socket.if_nametoindex('en0'))
            except OSError:
                self.close()
                raise RuntimeError('Wi-Fi 接口不可用，无法连接挂灯')

    def sendto(self,*args):
        try:
            return super().sendto(*args)
        except OSError as exc:
            (Path.home()/'Library/Logs/LightVoice-udp.log').write_text(f'{time.time()} sendto {exc.errno}')
            raise

    def settimeout(self, seconds):
        # Retry dropped LAN packets sooner, including the discovery handshake.
        super().settimeout(min(seconds, 1.5) if seconds is not None else None)

# Scope the interface selection to python-miio, leaving other networking untouched.
_wifi_socket = types.SimpleNamespace(**vars(socket))
_wifi_socket.socket = WifiSocket
miioprotocol.socket = _wifi_socket
def connect():
    config=json.loads(CONFIG.read_text())
    if config.get('model')!='yeelink.light.lamp22':raise ValueError('设备型号不匹配')
    dev=Device(config['ip'],config['token'])
    info=None
    for attempt in range(3):
        try:
            info=dev.info()
            break
        except Exception:
            if attempt==2: raise
            time.sleep(1)
    if info.model!='yeelink.light.lamp22':raise ValueError('实际设备型号不匹配')
    return dev

def read_power(device):
    result=device.send('get_properties',[{'did':'light','siid':2,'piid':1}])
    item=result[0]
    if item.get('code')!=0 or not isinstance(item.get('value'),bool):raise RuntimeError('设备没有确认开关状态')
    return item['value']

def set_power(device,on):
    if not isinstance(on,bool):raise ValueError('开关状态必须为布尔值')
    result=device.send('set_properties',[{'did':'light','siid':2,'piid':1,'value':on}])
    if not result or result[0].get('code')!=0:raise RuntimeError('设备没有确认开关命令')
    return read_power(device)

if __name__=='__main__':
    import sys
    dev=connect()
    if len(sys.argv)==1 or sys.argv[1]=='status': print('当前状态：', '开' if read_power(dev) else '关')
    elif sys.argv[1] in ('on','off'):
        desired=sys.argv[1]=='on';actual=set_power(dev,desired)
        print('状态：','开' if actual else '关')
        if actual!=desired:raise SystemExit('设备状态与请求不一致')
    else:raise SystemExit('用法：python src/miot_lamp.py [status|on|off]')
