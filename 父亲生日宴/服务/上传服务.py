#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import json
import re
import shutil
from http.server import HTTPServer, BaseHTTPRequestHandler

# 配置文件存放路径
PORT = 8000
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML_DIR = os.path.join(BASE_DIR, '网页')

# 自适应音频存放路径：若服务器生产环境存在 /var/www/html/audio 则直接使用，否则自适应本地的 '音频' 文件夹
if os.path.exists('/var/www/html/audio'):
    AUDIO_DIR = '/var/www/html/audio'
    JSON_PATH = '/root/baba_service/program_list.json'
else:
    AUDIO_DIR = os.path.join(BASE_DIR, '音频')
    JSON_PATH = os.path.join(BASE_DIR, 'program_list.json')

# 默认 10 个节目的初始模板数据
INITIAL_PROGRAMS = [
    { "id": 1, "title": "合唱：《今天是你的生日》", "performer": "兄弟姐妹", "audioState": "missing", "fileName": "" },
    { "id": 2, "title": "独唱", "performer": "吴振发", "audioState": "missing", "fileName": "" },
    { "id": 3, "title": "电吹管表演", "performer": "蔡家杰老师", "audioState": "self", "fileName": "" },
    { "id": 4, "title": "舞蹈：《亲爱的你》", "performer": "吴惠芳", "audioState": "ready", "fileName": "program_4.mp3" },
    { "id": 5, "title": "相相朗诵", "performer": "吴相羽", "audioState": "missing", "fileName": "" },
    { "id": 6, "title": "舞蹈：《baby》", "performer": "胡洁", "audioState": "missing", "fileName": "" },
    { "id": 7, "title": "独唱【待定曲目】", "performer": "沈铁军", "audioState": "missing", "fileName": "" },
    { "id": 8, "title": "吉他弹唱", "performer": "奔奔一家", "audioState": "self", "fileName": "" },
    { "id": 9, "title": "拉丁舞", "performer": "何俊、胡洁", "audioState": "ready", "fileName": "program_9.mp3" },
    { "id": 10, "title": "大合唱：《明天会更好》", "performer": "俊俊等二代", "audioState": "missing", "fileName": "" }
]

def load_and_sync_programs():
    """读取节目 JSON 数据，并与底盘物理音频文件系统做状态强校对，确保数据 100% 一致"""
    # 确保文件夹存在
    if not os.path.exists(AUDIO_DIR):
        os.makedirs(AUDIO_DIR)
        
    programs = []
    
    # 1. 尝试读取 JSON，若不存在则使用模板初始化落盘
    if not os.path.exists(JSON_PATH):
        programs = list(INITIAL_PROGRAMS)
        save_programs(programs)
    else:
        try:
            with open(JSON_PATH, 'r', encoding='utf-8') as f:
                programs = json.load(f)
        except Exception as e:
            print(f"Error reading JSON: {e}, falling back to template")
            programs = list(INITIAL_PROGRAMS)
            save_programs(programs)

    # 2. 核心状态物理校对引擎：检测物理硬盘上的音频现状，自动平平稳修正 JSON
    # 获取音频目录下所有真实物理文件列表
    physical_files = os.listdir(AUDIO_DIR)
    
    # 制作映射：前缀 program_X. 对应完整的物理文件名
    file_map = {}
    for f in physical_files:
        if os.path.isfile(os.path.join(AUDIO_DIR, f)) and not f.startswith('.'):
            match = re.match(r'^program_(\d+)\.', f)
            if match:
                id_num = int(match.group(1))
                file_map[id_num] = f

    updated = False
    for prog in programs:
        p_id = prog['id']
        has_file = p_id in file_map
        
        # 情况 1：物理文件存在，但状态不是 ready
        if has_file and prog['audioState'] != 'ready':
            prog['audioState'] = 'ready'
            prog['fileName'] = file_map[p_id]
            updated = True
            
        # 情况 2：物理文件被删除，但状态依然标为 ready
        elif not has_file and prog['audioState'] == 'ready':
            prog['audioState'] = 'missing'
            prog['fileName'] = ""
            updated = True

    # 如果发生状态微调，自动回写硬盘以防不一致
    if updated:
        save_programs(programs)
        
    return programs

def save_programs(programs):
    """保存节目单至 JSON 硬盘"""
    try:
        # 确保保存目录存在
        json_dir = os.path.dirname(JSON_PATH)
        if json_dir and not os.path.exists(json_dir):
            os.makedirs(json_dir)
            
        with open(JSON_PATH, 'w', encoding='utf-8') as f:
            json.dump(programs, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving JSON: {e}")

class UploadHandler(BaseHTTPRequestHandler):
    def end_headers(self):
        # 允许跨域请求，便于联调
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        # 路由 1: 获取通过物理校对的最新节目单与音频数据 (全局唯一状态接口)
        if self.path == '/api/get-programs' or self.path == '/baba/api/get-programs':
            self.send_response(200)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.end_headers()
            
            programs = load_and_sync_programs()
            self.wfile.write(json.dumps(programs, ensure_ascii=False).encode('utf-8'))
            return

        # 降级路由: 获取简单音频文件列表 (保留兼容)
        if self.path == '/api/list' or self.path == '/baba/api/list':
            self.send_response(200)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.end_headers()
            
            files = []
            if os.path.exists(AUDIO_DIR):
                for f in os.listdir(AUDIO_DIR):
                    if os.path.isfile(os.path.join(AUDIO_DIR, f)) and not f.startswith('.'):
                        files.append(f)
            
            self.wfile.write(json.dumps(files, ensure_ascii=False).encode('utf-8'))
            return

        # 路由 2: 音频文件的流式/静态读取
        if self.path.startswith('/audio/') or self.path.startswith('/baba/audio/'):
            if self.path.startswith('/baba/audio/'):
                filename = self.path[12:] # 截取 /baba/audio/ 后面的文件名
            else:
                filename = self.path[7:] # 截取 /audio/ 后面的文件名
            # 安全校验
            filename = os.path.basename(filename)
            file_path = os.path.join(AUDIO_DIR, filename)
            
            if os.path.exists(file_path) and os.path.isfile(file_path):
                self.send_response(200)
                if filename.endswith('.mp3'):
                    self.send_header('Content-type', 'audio/mpeg')
                elif filename.endswith('.wav'):
                    self.send_header('Content-type', 'audio/wav')
                elif filename.endswith('.m4a'):
                    self.send_header('Content-type', 'audio/mp4')
                else:
                    self.send_header('Content-type', 'application/octet-stream')
                
                file_size = os.path.getsize(file_path)
                self.send_header('Content-Length', str(file_size))
                self.end_headers()
                
                with open(file_path, 'rb') as f:
                    shutil.copyfileobj(f, self.wfile)
                return
            else:
                self.send_error(404, 'File Not Found')
                return

        # 路由 3: 静态网页托管 (本地调试用)
        if self.path == '/' or self.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            index_path = os.path.join(HTML_DIR, 'index.html')
            if os.path.exists(index_path):
                with open(index_path, 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.wfile.write("<h1>Baba Website Under Construction</h1><p>HTML file not found in '网页/index.html'</p>".encode('utf-8'))
            return

        self.send_error(404, 'Not Found')

    def do_POST(self):
        # 接口 1: 手动同步自备/需备状态 (跨手机绝对一致)
        if self.path == '/api/self' or self.path == '/baba/api/self':
            content_length = int(self.headers.get('Content-Length', 0))
            body_data = self.rfile.read(content_length).decode('utf-8')
            
            try:
                params = json.loads(body_data)
                prog_id = int(params.get('program_id'))
                action = params.get('action') # 'set' 或 'clear'
            except Exception as e:
                self.send_error(400, f'Bad JSON Parameters: {e}')
                return
                
            programs = load_and_sync_programs()
            target_prog = next((p for p in programs if p['id'] == prog_id), None)
            
            if not target_prog:
                self.send_error(404, 'Program Not Found')
                return
                
            if action == 'set':
                # 设为自备
                target_prog['audioState'] = 'self'
                target_prog['fileName'] = ''
                # 物理删除硬盘中对应的旧音频以保持绝对纯净
                if os.path.exists(AUDIO_DIR):
                    for f in os.listdir(AUDIO_DIR):
                        if f.startswith(f"program_{prog_id}."):
                            try:
                                os.remove(os.path.join(AUDIO_DIR, f))
                            except Exception as e:
                                print(f"Error deleting program_{prog_id} file: {e}")
            else:
                # 设为需筹备
                target_prog['audioState'] = 'missing'
                
            save_programs(programs)
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'success': True}).encode('utf-8'))
            return

        # 接口 2: 手机端实时编辑更新节目文字 (全家族协同一致)
        if self.path == '/api/update' or self.path == '/baba/api/update':
            content_length = int(self.headers.get('Content-Length', 0))
            body_data = self.rfile.read(content_length).decode('utf-8')
            
            try:
                params = json.loads(body_data)
                prog_id = int(params.get('id'))
                title = params.get('title')
                performer = params.get('performer')
            except Exception as e:
                self.send_error(400, f'Bad JSON Parameters: {e}')
                return
                
            programs = load_and_sync_programs()
            target_prog = next((p for p in programs if p['id'] == prog_id), None)
            
            if not target_prog:
                self.send_error(404, 'Program Not Found')
                return
                
            # 写入最新名字和演出者
            target_prog['title'] = title
            target_prog['performer'] = performer
            
            save_programs(programs)
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'success': True}).encode('utf-8'))
            return

        # 接口 3: 真实音频文件上传及 JSON 联动重构
        if self.path == '/api/upload' or self.path == '/baba/api/upload':
            content_type = self.headers.get('Content-Type')
            if not content_type or 'multipart/form-data' not in content_type:
                self.send_error(400, 'Bad Request: Content-Type must be multipart/form-data')
                return
                
            boundary_match = re.search(r'boundary=([^;]+)', content_type)
            if not boundary_match:
                self.send_error(400, 'Bad Request: boundary not found')
                return
            
            boundary = boundary_match.group(1).encode('utf-8')
            content_length = int(self.headers.get('Content-Length', 0))
            
            body_data = self.rfile.read(content_length)
            parts = body_data.split(b'--' + boundary)
            
            program_id = None
            file_data = None
            filename = None
            
            for part in parts:
                if not part or part == b'--\r\n' or part == b'\r\n':
                    continue
                
                header_part, *data_part = part.split(b'\r\n\r\n')
                if not data_part:
                    continue
                
                actual_data = b'\r\n\r\n'.join(data_part)
                if actual_data.endswith(b'\r\n'):
                    actual_data = actual_data[:-2]
                
                header_text = header_part.decode('utf-8', errors='ignore')
                
                if 'name="program_id"' in header_text:
                    program_id = actual_data.decode('utf-8').strip()
                elif 'name="file"' in header_text:
                    file_data = actual_data
                    fn_match = re.search(r'filename="([^"]+)"', header_text)
                    if fn_match:
                        filename = fn_match.group(1)
            
            if not program_id or not file_data or not filename:
                self.send_response(400)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'Missing program_id or file data'}).encode('utf-8'))
                return
                
            prog_id = int(program_id)
            _, ext = os.path.splitext(filename)
            if not ext:
                ext = '.mp3'
            
            # 清理该节目在物理盘上对应的任何其他旧文件以防共存混乱
            if not os.path.exists(AUDIO_DIR):
                os.makedirs(AUDIO_DIR)
            
            for f in os.listdir(AUDIO_DIR):
                if f.startswith(f"program_{prog_id}."):
                    try:
                        os.remove(os.path.join(AUDIO_DIR, f))
                    except Exception as e:
                        print(f"Error removing old file {f}: {e}")
            
            # 保存新音频至硬盘
            new_filename = f"program_{prog_id}{ext.lower()}"
            save_path = os.path.join(AUDIO_DIR, new_filename)
            
            with open(save_path, 'wb') as f:
                f.write(file_data)
                
            print(f"Successfully saved uploaded file: {new_filename}")
            
            # 【重要】更新 JSON 全局协同状态
            programs = load_and_sync_programs()
            target_prog = next((p for p in programs if p['id'] == prog_id), None)
            if target_prog:
                target_prog['audioState'] = 'ready'
                target_prog['fileName'] = new_filename
                save_programs(programs)
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'success': True, 'filename': new_filename}).encode('utf-8'))
            return

        self.send_error(404, 'Not Found')

def run_server():
    # 启动时自动加载并校对数据
    load_and_sync_programs()
    
    server_address = ('', PORT)
    httpd = HTTPServer(server_address, UploadHandler)
    print(f"Server is running on http://localhost:{PORT}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()

if __name__ == '__main__':
    run_server()
