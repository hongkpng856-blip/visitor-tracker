#!/usr/bin/env python3
"""
訪客追蹤網站 - Render 雲端部署版
自動記錄所有訪客 IP
"""

from flask import Flask, request, jsonify, render_template_string
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)

# Render 會自動設置 PORT
PORT = int(os.environ.get('PORT', 5000))

# 資料庫路徑（Render 使用 /tmp 或相對路徑）
DB_PATH = os.environ.get('DATABASE_URL', 'visitor_logs.db')

# HTML 模板
INDEX_HTML = '''<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>訪客追蹤網站</title>
    <style>
        * { box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 1000px; margin: 0 auto; padding: 20px; background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); min-height: 100vh; color: #fff; }
        h1 { text-align: center; margin-bottom: 10px; }
        .subtitle { text-align: center; color: #888; margin-bottom: 30px; }
        .your-ip { background: linear-gradient(135deg, #00d2ff 0%, #3a7bd5 100%); padding: 30px; border-radius: 16px; text-align: center; margin-bottom: 20px; box-shadow: 0 8px 32px rgba(0,0,0,0.3); }
        .your-ip h2 { margin: 0 0 10px 0; font-size: 18px; }
        .your-ip .ip { font-size: 36px; font-weight: bold; }
        .your-ip .time { font-size: 14px; opacity: 0.8; margin-top: 10px; }
        .status { text-align: center; padding: 15px; border-radius: 12px; margin-bottom: 20px; }
        .status.success { background: rgba(46, 204, 113, 0.2); color: #2ecc71; }
        .status.loading { background: rgba(52, 152, 219, 0.2); color: #3498db; }
        .summary { display: flex; gap: 15px; margin-bottom: 20px; flex-wrap: wrap; }
        .summary-card { flex: 1; min-width: 150px; background: rgba(255,255,255,0.1); padding: 20px; border-radius: 12px; text-align: center; }
        .summary-card h4 { margin: 0 0 5px 0; color: #888; font-size: 14px; }
        .summary-card .number { font-size: 32px; font-weight: bold; color: #00d2ff; }
        .records { background: rgba(255,255,255,0.05); border-radius: 16px; padding: 20px; }
        .records h3 { margin-top: 0; }
        table { width: 100%; border-collapse: collapse; margin-top: 15px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid rgba(255,255,255,0.1); }
        th { background: rgba(0,210,255,0.2); color: #00d2ff; }
        tr:hover { background: rgba(255,255,255,0.05); }
        .ip-badge { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 4px 12px; border-radius: 20px; font-size: 13px; }
        .time-badge { color: #888; font-size: 13px; }
        .ua-text { font-size: 11px; color: #666; max-width: 200px; overflow: hidden; text-overflow: ellipsis; }
        .refresh-btn { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; padding: 10px 20px; border-radius: 8px; cursor: pointer; font-size: 14px; margin-top: 10px; }
        .refresh-btn:hover { opacity: 0.9; }
        .auto-badge { display: inline-block; background: #2ecc71; color: white; padding: 4px 10px; border-radius: 12px; font-size: 12px; margin-left: 10px; }
        .cloud-badge { display: inline-block; background: #9b59b6; color: white; padding: 4px 10px; border-radius: 12px; font-size: 12px; margin-left: 10px; }
    </style>
</head>
<body>
    <h1>🌐 訪客追蹤網站 <span class="auto-badge">自動記錄</span> <span class="cloud-badge">Render 雲端</span></h1>
    <p class="subtitle">每次訪問自動記錄 IP，無需任何操作</p>
    
    <div class="your-ip">
        <h2>📍 你的 IP 地址</h2>
        <div class="ip" id="yourIP">載入中...</div>
        <div class="time" id="visitTime"></div>
    </div>
    
    <div class="status loading" id="status">
        🔄 正在自動記錄您的訪問...
    </div>
    
    <div class="summary">
        <div class="summary-card">
            <h4>總訪問次數</h4>
            <div class="number" id="totalVisits">-</div>
        </div>
        <div class="summary-card">
            <h4>獨立 IP 數量</h4>
            <div class="number" id="uniqueIPs">-</div>
        </div>
        <div class="summary-card">
            <h4>最後訪問時間</h4>
            <div class="number" id="lastVisit" style="font-size: 16px;">-</div>
        </div>
    </div>
    
    <div class="records">
        <h3>📊 訪問記錄（最近 50 筆）</h3>
        <button class="refresh-btn" onclick="loadRecords()">🔄 刷新記錄</button>
        <table id="recordsTable">
            <thead>
                <tr>
                    <th>#</th>
                    <th>IP 地址</th>
                    <th>訪問時間</th>
                    <th>瀏覽器</th>
                </tr>
            </thead>
            <tbody></tbody>
        </table>
    </div>
    
    <script>
        // 頁面載入時自動記錄訪客
        function autoRecordVisit() {
            fetch('/api/visit', { method: 'POST' })
                .then(r => r.json())
                .then(data => {
                    document.getElementById('yourIP').textContent = data.ip;
                    document.getElementById('visitTime').textContent = '訪問時間: ' + data.timestamp;
                    document.getElementById('status').className = 'status success';
                    document.getElementById('status').textContent = '✅ 已自動記錄您的訪問！';
                    document.getElementById('totalVisits').textContent = data.total_visits;
                    loadRecords();
                    loadSummary();
                })
                .catch(err => {
                    document.getElementById('status').className = 'status';
                    document.getElementById('status').style.background = 'rgba(231,76,60,0.2)';
                    document.getElementById('status').textContent = '❌ 記錄失敗: ' + err.message;
                });
        }
        
        function loadRecords() {
            fetch('/api/records')
                .then(r => r.json())
                .then(data => {
                    const tbody = document.querySelector('#recordsTable tbody');
                    tbody.innerHTML = data.records.map((r, i) => `
                        <tr>
                            <td>${i + 1}</td>
                            <td><span class="ip-badge">${r.ip}</span></td>
                            <td><span class="time-badge">${r.time}</span></td>
                            <td class="ua-text">${r.user_agent}</td>
                        </tr>
                    `).join('');
                });
        }
        
        function loadSummary() {
            fetch('/api/summary')
                .then(r => r.json())
                .then(data => {
                    document.getElementById('totalVisits').textContent = data.total_visits;
                    document.getElementById('uniqueIPs').textContent = data.unique_ips;
                    document.getElementById('lastVisit').textContent = data.last_visit || '無記錄';
                });
        }
        
        // 🎯 頁面載入時自動執行
        autoRecordVisit();
    </script>
</body>
</html>
'''

def init_db():
    """初始化資料庫"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            user_agent TEXT,
            referer TEXT
        )
    ''')
    conn.commit()
    conn.close()

def get_db():
    """獲取資料庫連接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    """首頁"""
    return render_template_string(INDEX_HTML)

@app.route('/api/visit', methods=['POST'])
def record_visit():
    """自動記錄訪客"""
    # 獲取真實 IP（Render 會通過 X-Forwarded-For 傳遞）
    ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    if ',' in str(ip):
        ip = ip.split(',')[0].strip()
    
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    user_agent = request.headers.get('User-Agent', 'Unknown')
    referer = request.headers.get('Referer', '')
    
    # 儲存到資料庫
    conn = get_db()
    c = conn.cursor()
    c.execute(
        'INSERT INTO visits (ip, timestamp, user_agent, referer) VALUES (?, ?, ?, ?)',
        (ip, timestamp, user_agent, referer)
    )
    conn.commit()
    
    c.execute('SELECT COUNT(*) FROM visits')
    total_visits = c.fetchone()[0]
    conn.close()
    
    return jsonify({
        'success': True,
        'ip': ip,
        'timestamp': timestamp,
        'total_visits': total_visits
    })

@app.route('/api/records')
def get_records():
    """獲取最近 50 筆記錄"""
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM visits ORDER BY id DESC LIMIT 50')
    rows = c.fetchall()
    conn.close()
    
    records = []
    for row in rows:
        ua = row['user_agent'] or ''
        records.append({
            'id': row['id'],
            'ip': row['ip'],
            'time': row['timestamp'],
            'user_agent': ua[:40] + '...' if len(ua) > 40 else ua
        })
    
    return jsonify({'records': records})

@app.route('/api/summary')
def get_summary():
    """獲取統計摘要"""
    conn = get_db()
    c = conn.cursor()
    
    c.execute('SELECT COUNT(*) FROM visits')
    total_visits = c.fetchone()[0]
    
    c.execute('SELECT COUNT(DISTINCT ip) FROM visits')
    unique_ips = c.fetchone()[0]
    
    c.execute('SELECT timestamp FROM visits ORDER BY id DESC LIMIT 1')
    row = c.fetchone()
    last_visit = row[0] if row else None
    conn.close()
    
    return jsonify({
        'total_visits': total_visits,
        'unique_ips': unique_ips,
        'last_visit': last_visit
    })

@app.route('/api/ip/<ip_address>')
def get_ip_records(ip_address):
    """查詢特定 IP 的所有記錄"""
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM visits WHERE ip = ? ORDER BY id DESC', (ip_address,))
    rows = c.fetchall()
    conn.close()
    
    records = [{
        'id': r['id'],
        'ip': r['ip'],
        'time': r['timestamp'],
        'user_agent': r['user_agent']
    } for r in rows]
    
    return jsonify({'ip': ip_address, 'count': len(records), 'records': records})

# 初始化資料庫
init_db()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=PORT)
