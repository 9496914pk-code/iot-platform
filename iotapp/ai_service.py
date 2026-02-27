"""
AI 识别服务 - 百度AI API 集成
文档: https://ai.baidu.com/ai-doc/IMAGERECOGNITION
"""
import base64
import json
import requests
from django.conf import settings


class AIService:
    """AI 识别服务基类"""
    
    @staticmethod
    def recognize(image_data, task_type):
        """识别入口"""
        if task_type == 'object':
            return AIService.object_detection(image_data)
        elif task_type == 'ocr':
            return AIService.ocr(image_data)
        elif task_type == 'classify':
            return AIService.image_classify(image_data)
        elif task_type == 'face':
            return AIService.face_detect(image_data)
        return {'error': '未知识别类型'}
    
    @staticmethod
    def get_access_token():
        """获取百度AI access_token"""
        api_key = getattr(settings, 'BAIDU_API_KEY', '')
        secret_key = getattr(settings, 'BAIDU_SECRET_KEY', '')
        
        if not api_key or not secret_key:
            return None
        
        url = 'https://aip.baidubce.com/oauth/2.0/token'
        params = {
            'grant_type': 'client_credentials',
            'client_id': api_key,
            'client_secret': secret_key
        }
        try:
            response = requests.post(url, params=params, timeout=10)
            data = response.json()
            return data.get('access_token')
        except Exception:
            return None
    
    @staticmethod
    def object_detection(image_data):
        """目标检测 - 百度AI"""
        access_token = AIService.get_access_token()
        if not access_token:
            return None
        
        url = f'https://aip.baidubce.com/rest/2.0/image-classify/v1/object_detect?access_token={access_token}'
        
        if image_data.startswith('data:'):
            base64_data = image_data.split(',')[1]
        else:
            base64_data = image_data
        
        data = {'image': base64_data, 'with_face': 0}
        
        try:
            response = requests.post(url, data=data, timeout=15)
            result = response.json()
            
            if 'result' in result:
                objects = []
                for item in result['result'][:10]:
                    objects.append({
                        'name': item.get('name', '未知'),
                        'confidence': round(item.get('score', 0), 2),
                        'bbox': [
                            item.get('left', 0),
                            item.get('top', 0),
                            item.get('left', 0) + item.get('width', 0),
                            item.get('top', 0) + item.get('height', 0)
                        ]
                    })
                return {'objects': objects}
            return None
        except Exception:
            return None
    
    @staticmethod
    def ocr(image_data):
        """文字识别 - 百度AI"""
        access_token = AIService.get_access_token()
        if not access_token:
            return None
        
        url = f'https://aip.baidubce.com/rest/2.0/ocr/v1/general_basic?access_token={access_token}'
        
        if image_data.startswith('data:'):
            base64_data = image_data.split(',')[1]
        else:
            base64_data = image_data
        
        data = {'image': base64_data}
        
        try:
            response = requests.post(url, data=data, timeout=15)
            result = response.json()
            
            if 'words_result' in result:
                texts = []
                for item in result['words_result'][:10]:
                    texts.append({
                        'content': item.get('words', ''),
                        'confidence': 0.95
                    })
                return {'texts': texts}
            return None
        except Exception:
            return None
    
    @staticmethod
    def image_classify(image_data):
        """图像分类 - 百度AI"""
        access_token = AIService.get_access_token()
        if not access_token:
            return None
        
        url = f'https://aip.baidubce.com/rest/2.0/image-classify/v1/advanced_general?access_token={access_token}'
        
        if image_data.startswith('data:'):
            base64_data = image_data.split(',')[1]
        else:
            base64_data = image_data
        
        data = {'image': base64_data}
        
        try:
            response = requests.post(url, data=data, timeout=15)
            result = response.json()
            
            if 'result' in result and result['result']:
                top = result['result'][0]
                return {
                    'category': top.get('keyword', '未知'),
                    'confidence': round(top.get('score', 0), 2),
                    'tags': [item['keyword'] for item in result['result'][:5]]
                }
            return None
        except Exception:
            return None
    
    @staticmethod
    def face_detect(image_data):
        """人脸检测 - 百度AI"""
        access_token = AIService.get_access_token()
        if not access_token:
            return None
        
        url = f'https://aip.baidubce.com/rest/2.0/face/v3/detect?access_token={access_token}'
        
        if image_data.startswith('data:'):
            base64_data = image_data.split(',')[1]
        else:
            base64_data = image_data
        
        data = {
            'image': base64_data,
            'image_type': 'BASE64',
            'face_field': 'age,gender,emotion'
        }
        
        try:
            response = requests.post(url, json=data, timeout=15)
            result = response.json()
            
            if 'result' in result and result['result']['face_list']:
                faces = []
                for face in result['result']['face_list'][:5]:
                    faces.append({
                        'age': face.get('age', 0),
                        'gender': face.get('gender', {}).get('type', 'unknown'),
                        'emotion': face.get('emotion', {}).get('type', 'neutral'),
                        'confidence': round(face.get('face_probability', 0), 2)
                    })
                return {'faces': faces}
            return None
        except Exception:
            return None
