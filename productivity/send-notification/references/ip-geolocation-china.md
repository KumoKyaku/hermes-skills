# IP Geolocation in China

## Reliable Services

| Service | Endpoint | Reliable for China? |
|---------|----------|-------------------|
| **ip-api.com** | `http://ip-api.com/json/{ip}?lang=zh-CN` | ✅ Yes — correctly maps China Mobile IPs |
| IP.SB | `https://api.ip.sb/geoip/{ip}` | ✅ Yes |

## Unreliable Services

| Service | Why it fails |
|---------|-------------|
| **ipinfo.io** | Maps Chinese mobile IPs (AS9808) to wrong city. E.g. Guangzhou → Shanghai. |

## Key Lesson

China Mobile carrier IPs (AS9808) are frequently mis-geolocated by ipinfo.io.
Always use **ip-api.com** for Chinese IPs.

```bash
curl -s http://ip-api.com/json?lang=zh-CN
```
