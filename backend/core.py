"""采集核心：5 个 UI 无关的采集函数。

每个函数签名统一为 ``run(params, log, stop)``：
- params: dict，任务参数
- log: callable(level, message)，level ∈ info / success / warning / error
- stop: threading.Event，置位后应尽快退出
返回 dict（结果摘要）。
"""
import csv
import json
import os
import time
from datetime import datetime

import pyautogui
from DrissionPage import ChromiumPage

# 结果目录：backend/ 的上一级 = 抖音采集工具/output，与桌面版共享
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

COMMENT_HEADERS = ['评论内容(text)', '用户名(nickname)', 'IP属地(ip_label)',
                   '时间', '用户抖音号(uid)', '点赞']


def ensure_output_dir():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    return OUTPUT_DIR


def output_path(filename):
    return os.path.join(ensure_output_dir(), filename)


def _now():
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())


# ---------------------------------------------------------------------------
# 任务一：按关键词采集评论
# ---------------------------------------------------------------------------
def comment_keyword(params, log, stop):
    keyword = (params.get("keyword") or "").strip()
    scroll_video = int(params.get("scroll_video") or 5)
    scroll_comment = int(params.get("scroll_comment") or 5)
    x = int(params.get("x") or 2761)
    y = int(params.get("y") or 584)

    driver = ChromiumPage()
    driver.listen.start('https://www.douyin.com/aweme/v1/web/comment/list/', method='GET')

    log("info", f"开始爬取关键词：{keyword}")
    log("info", "正在获取视频列表...")
    video_ids = _get_video_ids(driver, keyword, scroll_video, log, stop)
    log("success", f"共找到 {len(video_ids)} 个有效视频")

    if not video_ids:
        log("warning", "未找到任何视频！")
        return {"video_count": 0, "comment_count": 0}

    success = 0
    total = 0
    for idx, vid in enumerate(video_ids, 1):
        if stop.is_set():
            break
        log("info", f"处理第 {idx}/{len(video_ids)} 个视频，ID：{vid}")
        try:
            total += _crawl_comments(driver, vid, keyword, scroll_comment, x, y, log, stop)
            success += 1
            time.sleep(1)
        except Exception as e:
            log("error", f"处理视频 {vid} 出错：{e}")

    log("success", f"爬取完成！成功处理 {success}/{len(video_ids)} 个视频，共 {total} 条评论")
    return {"video_count": success, "comment_count": total}


def _get_video_ids(driver, keyword, scroll_times, log, stop):
    video_ids = []
    search_url = (f'https://www.douyin.com/jingxuan/search/{keyword}'
                  f'?aid=44be88e9-0266-4020-8f8b-7f864e8670e9&type=general')
    driver.get(search_url)
    time.sleep(3)

    for i in range(scroll_times):
        if stop.is_set():
            break
        log("info", f"视频列表滚动中... {i + 1}/{scroll_times}")
        driver.run_js('window.scrollTo(0, document.body.scrollHeight);')
        time.sleep(1.5)

        cards = driver.eles('css:div.AMqhOzPC')
        for card in cards:
            card_id = card.attr('id')
            if card_id and '_' in card_id:
                vid = card_id.split('_')[-1]
                if vid.isdigit() and vid not in video_ids:
                    video_ids.append(vid)

    return list(set(video_ids))


def _crawl_comments(driver, video_id, keyword, scroll_times, x, y, log, stop):
    all_comments = []
    driver.get(f'https://www.douyin.com/video/{video_id}?modeFrom=searchResult')
    time.sleep(2)

    for i in range(scroll_times):
        if stop.is_set():
            break
        log("info", f"评论滚动中... {i + 1}/{scroll_times}")
        pyautogui.moveTo(x, y, duration=1)
        pyautogui.scroll(-2000)
        time.sleep(2)

        resp = driver.listen.wait(timeout=5)
        if resp:
            try:
                data = resp.response.body
                if isinstance(data, dict) and 'comments' in data:
                    new_comments = data['comments']
                    all_comments.extend(new_comments)
                    log("info", f"获取到 {len(new_comments)} 条评论，累计 {len(all_comments)} 条")
            except Exception as e:
                log("error", f"解析视频 {video_id} 评论失败：{e}")
                continue

    if all_comments:
        _save_comments(all_comments, keyword)
        log("success", f"视频 {video_id}：成功爬取 {len(all_comments)} 条评论")
    else:
        log("warning", f"视频 {video_id}：未获取到评论")
    return len(all_comments)


def _save_comments(comments, keyword):
    csv_filename = output_path(f'抖音评论_提取结果_{keyword}.csv')
    with open(csv_filename, 'a+', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=COMMENT_HEADERS)
        writer.writeheader()
        for comment in comments:
            create_time = comment.get('create_time', 0)
            local_time = datetime.fromtimestamp(create_time) if create_time else '未知'
            writer.writerow({
                '评论内容(text)': comment.get('text', '未知'),
                '用户名(nickname)': comment.get('user', {}).get('nickname', '未知'),
                'IP属地(ip_label)': comment.get('ip_label', '未知'),
                '时间': local_time,
                '用户抖音号(uid)': comment.get('user', {}).get(
                    'short_id', comment.get('user', {}).get('uid', '未知')),
                '点赞': comment.get('digg_count', 0),
            })


# ---------------------------------------------------------------------------
# 任务二：按直播链接采集弹幕
# ---------------------------------------------------------------------------
def danmaku(params, log, stop):
    live_url = (params.get("live_url") or "").strip()
    driver = ChromiumPage()
    captured = set()
    csv_file = output_path(f'douyin_live_danmaku_{time.strftime("%Y%m%d_%H%M%S")}.csv')

    with open(csv_file, 'w', newline='', encoding='utf-8-sig') as f:
        csv.DictWriter(f, fieldnames=['弹幕内容', '抓取时间']).writeheader()

    log("info", f"正在进入直播房间：{live_url}")
    driver.get(live_url)
    log("info", "开始抓取弹幕，点击「停止」结束...")

    while not stop.is_set():
        try:
            items = driver.eles('css:div[class*="chatroom"] span[class*="content"]', timeout=10)
            for item in items:
                if stop.is_set():
                    break
                try:
                    text = item.text.strip()
                    if text and text not in captured:
                        captured.add(text)
                        log("info", f"弹幕：{text}")
                        with open(csv_file, 'a', newline='', encoding='utf-8-sig') as f:
                            csv.DictWriter(f, fieldnames=['弹幕内容', '抓取时间']).writerow(
                                {'弹幕内容': text, '抓取时间': _now()})
                except Exception:
                    continue
            time.sleep(0.5)
        except Exception as e:
            log("error", f"采集过程中出现异常：{e}")
            time.sleep(1)

    log("success", f"采集停止，共获取 {len(captured)} 条不重复弹幕，已保存至 {csv_file}")
    return {"danmaku_count": len(captured)}


# ---------------------------------------------------------------------------
# 任务三：按视频链接采集单视频评论
# ---------------------------------------------------------------------------
def comment_video(params, log, stop):
    url = (params.get("url") or "").strip()
    name = (params.get("name") or "").strip() or "单视频评论"
    page = int(params.get("page") or 5)
    x = int(params.get("x") or 2761)
    y = int(params.get("y") or 584)

    driver = ChromiumPage()
    driver.listen.start('https://www.douyin.com/aweme/v1/web/comment/list/', method='GET')

    log("info", "打开页面...")
    driver.get(url)
    time.sleep(1)

    all_comments = []
    for i in range(page):
        if stop.is_set():
            break
        log("info", f"评论滚动中... {i + 1}/{page}")
        pyautogui.moveTo(x, y, duration=1)
        pyautogui.scroll(-2000)
        time.sleep(1.5)

        resp = driver.listen.wait(timeout=3)
        if resp:
            data = resp.response.body
            if isinstance(data, dict) and 'comments' in data:
                all_comments.append(data)

    if not all_comments:
        log("warning", "未获取到任何评论")
        return {"comment_count": 0}

    csv_filename = output_path(f'抖音评论_提取结果_{name}.csv')
    total = 0
    with open(csv_filename, 'a', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=COMMENT_HEADERS)
        writer.writeheader()
        for batch in all_comments:
            for comment in batch['comments']:
                create_time = comment.get('create_time', 0)
                local_time = datetime.fromtimestamp(create_time) if create_time else '未知'
                writer.writerow({
                    '评论内容(text)': comment.get('text', '未知'),
                    '用户名(nickname)': comment.get('user', {}).get('nickname', '未知'),
                    'IP属地(ip_label)': comment.get('ip_label', '未知'),
                    '时间': local_time,
                    '用户抖音号(uid)': comment.get('user', {}).get('short_id', '未知'),
                    '点赞': comment.get('digg_count', '未知'),
                })
                total += 1

    log("success", f"已提取 {total} 条评论到 {csv_filename}")
    return {"comment_count": total}


# ---------------------------------------------------------------------------
# 任务四：按关键词采集视频信息
# ---------------------------------------------------------------------------
VIDEO_FIELDNAMES = ['用户名', '用户uid', '用户ID', '粉丝数量', '发表时间', '视频awemeid',
                    '视频url', '视频描述', '视频时长', '点赞数量', '收藏数量', '评论数量',
                    '下载数量', '分享数量']


def video_info(params, log, stop):
    keyword = (params.get("keyword") or "").strip()
    max_pages = int(params.get("max_pages") or 50)

    filename = output_path(f'{keyword}.csv')
    with open(filename, 'w', encoding='utf-8', newline='') as f:
        csv.DictWriter(f, fieldnames=VIDEO_FIELDNAMES).writeheader()

    driver = ChromiumPage()
    driver.listen.start('www.douyin.com/aweme/v1/web/search/item', method='GET')

    url = f'https://www.douyin.com/search/{keyword}?type=video'
    log("info", f"访问 URL：{url}")
    driver.get(url)
    time.sleep(3)

    total = 0
    page = 0
    with open(filename, 'a', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=VIDEO_FIELDNAMES)
        for page in range(max_pages):
            if stop.is_set():
                break
            log("info", f"正在采集第 {page + 1} 页的数据内容")
            driver.scroll.to_bottom()
            time.sleep(2)

            try:
                resp = driver.listen.wait(timeout=10)
                json_data = resp.response.body
                with open(output_path('视频.json'), 'w', encoding='utf-8') as jf:
                    json.dump(json_data, jf, ensure_ascii=False, indent=2)
            except Exception as e:
                log("error", f"获取数据出错：{e}")
                continue

            if not json_data.get('has_more', False):
                log("success", "没有更多数据了，结束爬取")
                break

            count = 0
            for item in json_data.get('data', []):
                if stop.is_set():
                    break
                try:
                    info = _save_video_info(item['aweme_info'], log)
                    if info:
                        writer.writerow(info)
                        count += 1
                        total += 1
                        log("info", f"已写入：{info['用户名']} - {info['视频url']}")
                except Exception as e:
                    log("error", f"处理视频数据出错：{e}")
                    continue

            log("info", f"第 {page + 1} 页完成，新增 {count} 条数据")
            time.sleep(1)

    log("success", f"爬取完成，共处理 {page + 1} 页、{total} 条数据，已保存到 {filename}")
    return {"video_count": total}


def _save_video_info(video_data, log):
    try:
        minutes = video_data['video']['duration'] // 1000 // 60
        seconds = video_data['video']['duration'] // 1000 % 60
        return {
            '用户名': video_data['author']['nickname'].strip(),
            '用户uid': 'a' + str(video_data['author']['uid']),
            '用户ID': video_data['author']['sec_uid'],
            '粉丝数量': video_data['author']['follower_count'],
            '发表时间': time.strftime("%Y.%m.%d", time.localtime(video_data['create_time'])),
            '视频awemeid': 'a' + video_data['aweme_id'],
            '视频url': 'https://www.douyin.com/video/' + str(video_data['aweme_id']),
            '视频描述': video_data['desc'].strip().replace('\n', ''),
            '视频时长': f"{minutes:02d}:{seconds:02d}",
            '点赞数量': video_data['statistics']['digg_count'],
            '收藏数量': video_data['statistics']['collect_count'],
            '评论数量': video_data['statistics']['comment_count'],
            '下载数量': video_data['statistics']['download_count'],
            '分享数量': video_data['statistics']['share_count'],
        }
    except Exception as e:
        log("error", f"提取视频信息出错：{e}")
        return None


# ---------------------------------------------------------------------------
# 任务五：按关键词采集用户信息
# ---------------------------------------------------------------------------
def user_info(params, log, stop):
    key = (params.get("keyword") or "").strip()
    page = int(params.get("page") or 1)

    csv_file = output_path(f'douyin_users_{key}.csv')
    with open(csv_file, 'w', newline='', encoding='utf-8-sig') as f:
        csv.writer(f).writerow(['抖音昵称', '个人简介', '账号概览'])

    log("info", "启动浏览器...")
    driver = ChromiumPage()
    driver.get(f'https://www.douyin.com/jingxuan/search/{key}?type=user')

    for i in range(page):
        if stop.is_set():
            break
        driver.scroll.to_bottom()
        log("info", f"滚动加载第 {i + 1}/{page} 页")
        time.sleep(1)

    if stop.is_set():
        return {"user_count": 0}

    log("info", "等待用户卡片加载...")
    driver.wait.eles_loaded('css:li.SwZLHMKk.NNskZiB_', timeout=10)
    lis = driver.eles('css:li.SwZLHMKk.NNskZiB_')
    log("info", f"共找到 {len(lis)} 个用户")

    count = 0
    with open(csv_file, 'a', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        for li in lis:
            if stop.is_set():
                break
            try:
                nickname = li.ele('css:p.v9LWb7QE').text
            except Exception:
                nickname = ""
            try:
                jianjie = li.ele('css:p.Kdb5Km3i').text
            except Exception:
                jianjie = ""
            try:
                dagai = li.ele('css:div.jjebLXt0').text
            except Exception:
                dagai = ""

            writer.writerow([nickname, jianjie, dagai])
            count += 1
            log("info", f"已爬取 {count}/{len(lis)} | 昵称：{nickname}")

    log("success", f"爬取完成！共 {count} 条用户数据，已保存至 {csv_file}")
    return {"user_count": count}
