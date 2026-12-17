"""工具层：地名解析 + 天气查询。

- 地名解析用 Photon（基于 OpenStreetMap），免密钥，支持中文省市区县
- 天气数据用 Open-Meteo，免密钥、免费
"""

import re
from typing import Any

import httpx
from langchain_core.tools import tool


# WMO_CODES = {
#     0: '晴', 1: '少云', 2: '多云', 3: '阴',
#     45: '雾', 48: '雾凇',
#     51: '毛毛雨', 53: '毛毛雨', 55: '毛毛雨',
#     61: '小雨', 63: '中雨', 65: '大雨',
#     71: '小雪', 73: '中雪', 75: '大雪',
#     80: '阵雨', 81: '阵雨', 82: '强阵雨',
#     95: '雷阵雨', 96: '雷暴', 99: '强雷暴',
# }

WMO_CODES = {
    0: '☀️ 晴', 1: '🌤️ 少云', 2: '⛅ 多云', 3: '☁️ 阴',
    45: '🌫️ 雾', 48: '🌫️ 雾凇',
    51: '🌦️ 毛毛雨', 53: '🌦️ 毛毛雨', 55: '🌦️ 毛毛雨',
    61: '🌧️ 小雨', 63: '🌧️ 中雨', 65: '🌧️ 大雨',
    71: '🌨️ 小雪', 73: '🌨️ 中雪', 75: '🌨️ 大雪',
    80: '🌦️ 阵雨', 81: '🌧️ 阵雨', 82: '⛈️ 强阵雨',
    95: '⛈️ 雷阵雨', 96: '⛈️ 雷暴', 99: '⛈️ 强雷暴',
}

# 天气码 → Meteocons 动态图标名（图标名已实测可用）
WMO_ICONS = {
    0: 'clear-day', 1: 'partly-cloudy-day', 2: 'cloudy', 3: 'overcast',
    45: 'fog', 48: 'fog',
    51: 'drizzle', 53: 'drizzle', 55: 'drizzle',
    61: 'rain', 63: 'rain', 65: 'rain',
    71: 'snow', 73: 'snow', 75: 'snow',
    80: 'rain', 81: 'rain', 82: 'rain',
    95: 'thunderstorms', 96: 'thunderstorms', 99: 'thunderstorms',
}

ICON_BASE = 'https://unpkg.com/@meteocons/svg@latest/fill/{}.svg'
LAST_ICON = 'clear-day'          # 记住最近一次查到的图标名


def get_icon_url():
    """给界面层用的动态图标网址。"""
    return ICON_BASE.format(LAST_ICON)


PROVINCES = (
    '北京', '天津', '上海', '重庆', '河北', '山西', '辽宁', '吉林', '黑龙江',
    '江苏', '浙江', '安徽', '福建', '江西', '山东', '河南', '湖北', '湖南',
    '广东', '海南', '四川', '贵州', '云南', '陕西', '甘肃', '青海', '内蒙古',
    '广西', '西藏', '宁夏', '新疆', '香港', '澳门',
)


def _chinese(s: str) -> str:
    """只保留汉字，去掉藏文/蒙文/英文等后缀。"""
    return re.sub(r'[^\u4e00-\u9fa5]', '', s)


def _pick_best(features, province=None):
    """从 Photon 结果里挑中国境内的行政地名，跳过公司、河流、车站。"""
    for feat in features:
        p = feat['properties']
        if p.get('countrycode') != 'CN':
            continue
        if p.get('osm_key', '') not in ('place', 'boundary'):
            continue

        cn_name = _chinese(p.get('name', ''))
        if not cn_name.endswith(('省', '自治区', '市', '县', '区', '旗', '州')):
            continue

        label = ' / '.join(
            _chinese(p[k]) for k in ('name', 'city', 'state') if p.get(k)
        )
        # 输入带省名时，结果必须真的属于该省（避免"南开封"→天津南开区）
        if province and province not in label:
            continue

        lon, lat = feat['geometry']['coordinates']
        return lat, lon, label
    return None


def geocode_city(city: str):
    """把中文地名解析成 (纬度, 经度, 显示名)，失败返回 None。"""
    province = next((p for p in PROVINCES if city.startswith(p)), None)

    # 完整输入 → 省名 + 空格 + 剩余（帮 Photon 分词）→ 末尾 4/3/2 字
    keywords = [city]
    if province:
        rest = re.sub(r'^(省|自治区|市)', '', city[len(province):])
        spaced = f'{province} {rest}'.strip()
        if spaced and spaced not in keywords:
            keywords.append(spaced)
    for n in (4, 3, 2):
        tail = city[-n:]
        if len(city) >= n and tail not in keywords:
            keywords.append(tail)

    with httpx.Client(timeout=15, headers={'User-Agent': 'Mozilla/5.0'}) as client:
        for kw in keywords:
            r = client.get(
                'https://photon.komoot.io/api/',
                params={'q': kw, 'limit': 10},
            )
            r.raise_for_status()
            hit = _pick_best(r.json().get('features', []), province)
            if hit:
                return hit
    return None


@tool()
def get_weather(city: str) -> str:
    """查询指定城市当前的真实天气，返回天气状况、气温、湿度和风速。
    支持带省市的地名，例如：四川德阳中江、中江县、成都。"""

    global LAST_ICON

    try:
        geo = geocode_city(city)
        if not geo:
            return f'找不到城市：{city}'
        lat, lon, label = geo

        with httpx.Client(timeout=15) as client:
            data = client.get(
                'https://api.open-meteo.com/v1/forecast',
                params={
                    'latitude': lat,
                    'longitude': lon,
                    'current': 'temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m',
                    'timezone': 'Asia/Shanghai',
                },
            ).json()['current']

        weather = WMO_CODES.get(data['weather_code'], '未知')
        print('weather:', weather)
        LAST_ICON = WMO_ICONS.get(data['weather_code'],'cloudy')
        return (f"{label}当前{weather}，气温{data['temperature_2m']}°C，"
                f"湿度{data['relative_humidity_2m']}%，"
                f"风速{data['wind_speed_10m']}km/h")
    except Exception as e:
        return f'天气查询失败：{e}'
