#!/usr/bin/env python3
"""
خدمة الواتساب الحقيقية للUserBot
تدعم عدة مزودي خدمة: Whapi.Cloud, WhatsApp Cloud API, WAHA
"""

import json
import os
import asyncio
import aiohttp
import base64
from typing import Dict, Optional, Any
from cryptography.fernet import Fernet
import re

class WhatsAppService:
    """خدمة الواتساب الحقيقية مع دعم عدة مزودين"""
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.session_file = f"whatsapp_session_{user_id}.json"
        self.current_provider = None
        self.session_data = {}
        self.is_connected = False
        
        # تحميل الجلسة إن وجدت
        self.load_encrypted_session()
    
    def _get_encryption_key(self) -> bytes:
        """الحصول على مفتاح التشفير محسن للأمان"""
        # استخدام مفتاح أكثر أماناً مع معطيات إضافية
        secret_key = os.getenv('WHATSAPP_SECRET_KEY', 'default_secret_change_me')
        key_material = f"{secret_key}_{self.user_id}_whatsapp_session".encode()
        # استخدام hash آمن لإنتاج مفتاح 32 بايت
        import hashlib
        return base64.urlsafe_b64encode(hashlib.sha256(key_material).digest())
    
    def encrypt_and_save_session(self):
        """تشفير وحفظ بيانات الجلسة"""
        try:
            fernet = Fernet(self._get_encryption_key())
            encrypted_data = fernet.encrypt(json.dumps(self.session_data).encode())
            
            with open(self.session_file, 'wb') as f:
                f.write(encrypted_data)
            return True
        except Exception as e:
            print(f"❌ خطأ في حفظ جلسة الواتساب: {e}")
            return False
    
    def load_encrypted_session(self):
        """تحميل وفك تشفير بيانات الجلسة"""
        try:
            if os.path.exists(self.session_file):
                fernet = Fernet(self._get_encryption_key())
                
                with open(self.session_file, 'rb') as f:
                    encrypted_data = f.read()
                
                decrypted_data = fernet.decrypt(encrypted_data)
                self.session_data = json.loads(decrypted_data.decode())
                self.current_provider = self.session_data.get('provider')
                return True
            return False
        except Exception as e:
            print(f"❌ خطأ في تحميل جلسة الواتساب: {e}")
            return False
    
    def _normalize_phone_number(self, phone: str, provider: str = None) -> str:
        """تطبيع رقم الهاتف حسب المزود"""
        # إزالة الرموز غير الرقمية
        clean_phone = re.sub(r'[^\d+]', '', phone)
        
        # إضافة رمز الدولة إذا لم يكن موجوداً
        if not clean_phone.startswith('+'):
            if clean_phone.startswith('00'):
                clean_phone = '+' + clean_phone[2:]
            elif len(clean_phone) == 10:  # رقم محلي مصري مثلاً
                clean_phone = '+2' + clean_phone
            else:
                clean_phone = '+' + clean_phone
        
        # تنسيق خاص لكل مزود
        if provider == 'whapi':
            return clean_phone  # Whapi يقبل الصيغة +201234567890
        elif provider == 'cloud':
            return clean_phone[1:]  # Cloud API يريد بدون علامة +
        elif provider == 'waha':
            return clean_phone + '@c.us'  # WAHA يحتاج @c.us
        
        return clean_phone
    
    async def setup_whapi_cloud(self, api_key: str) -> bool:
        """إعداد اتصال Whapi.Cloud"""
        try:
            self.session_data = {
                'provider': 'whapi',
                'api_key': api_key,
                'base_url': 'https://gate.whapi.cloud'
            }
            
            # اختبار الاتصال
            if await self._test_whapi_connection():
                self.current_provider = 'whapi'
                self.is_connected = True
                self.encrypt_and_save_session()
                return True
            return False
        except Exception as e:
            print(f"❌ خطأ في إعداد Whapi.Cloud: {e}")
            return False
    
    async def setup_cloud_api(self, token: str, phone_id: str) -> bool:
        """إعداد اتصال WhatsApp Cloud API"""
        try:
            self.session_data = {
                'provider': 'cloud',
                'token': token,
                'phone_id': phone_id,
                'base_url': f'https://graph.facebook.com/v17.0/{phone_id}'
            }
            
            # اختبار الاتصال
            if await self._test_cloud_connection():
                self.current_provider = 'cloud'
                self.is_connected = True
                self.encrypt_and_save_session()
                return True
            return False
        except Exception as e:
            print(f"❌ خطأ في إعداد Cloud API: {e}")
            return False
    
    async def setup_waha(self, base_url: str, token: str = None) -> bool:
        """إعداد اتصال WAHA"""
        try:
            self.session_data = {
                'provider': 'waha',
                'base_url': base_url.rstrip('/'),
                'token': token
            }
            
            # اختبار الاتصال
            if await self._test_waha_connection():
                self.current_provider = 'waha'
                self.is_connected = True
                self.encrypt_and_save_session()
                return True
            return False
        except Exception as e:
            print(f"❌ خطأ في إعداد WAHA: {e}")
            return False
    
    async def _test_whapi_connection(self) -> bool:
        """اختبار اتصال Whapi.Cloud"""
        try:
            headers = {
                'Authorization': f"Bearer {self.session_data['api_key']}",
                'Content-Type': 'application/json'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.session_data['base_url']}/health",
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    return resp.status == 200
        except Exception:
            return False
    
    async def _test_cloud_connection(self) -> bool:
        """اختبار اتصال Cloud API"""
        try:
            headers = {
                'Authorization': f"Bearer {self.session_data['token']}",
                'Content-Type': 'application/json'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.session_data['base_url']}",
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    return resp.status in [200, 404]  # 404 طبيعي للمسار الأساسي
        except Exception:
            return False
    
    async def _test_waha_connection(self) -> bool:
        """اختبار اتصال WAHA"""
        try:
            headers = {}
            if self.session_data.get('token'):
                headers['Authorization'] = f"Bearer {self.session_data['token']}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.session_data['base_url']}/api/health",
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    return resp.status == 200
        except Exception:
            return False
    
    async def check_connection_status(self) -> Dict[str, Any]:
        """فحص حالة الاتصال"""
        if not self.current_provider:
            return {
                'connected': False,
                'provider': None,
                'message': 'لا يوجد اتصال مُعدّ'
            }
        
        try:
            if self.current_provider == 'whapi':
                connected = await self._test_whapi_connection()
            elif self.current_provider == 'cloud':
                connected = await self._test_cloud_connection()
            elif self.current_provider == 'waha':
                connected = await self._test_waha_connection()
            else:
                connected = False
            
            self.is_connected = connected
            
            return {
                'connected': connected,
                'provider': self.current_provider,
                'message': 'متصل' if connected else 'غير متصل'
            }
        except Exception as e:
            return {
                'connected': False,
                'provider': self.current_provider,
                'message': f'خطأ في الفحص: {str(e)}'
            }
    
    async def send_message(self, phone: str, message: str) -> Dict[str, Any]:
        """إرسال رسالة واتساب"""
        if not self.is_connected or not self.current_provider:
            return {
                'success': False,
                'message': 'غير متصل بخدمة الواتساب'
            }
        
        try:
            # تطبيع رقم الهاتف
            normalized_phone = self._normalize_phone_number(phone, self.current_provider)
            
            if self.current_provider == 'whapi':
                return await self._send_whapi_message(normalized_phone, message)
            elif self.current_provider == 'cloud':
                return await self._send_cloud_message(normalized_phone, message)
            elif self.current_provider == 'waha':
                return await self._send_waha_message(normalized_phone, message)
            else:
                return {
                    'success': False,
                    'message': 'مزود خدمة غير مدعوم'
                }
        except Exception as e:
            return {
                'success': False,
                'message': f'خطأ في الإرسال: {str(e)}'
            }
    
    async def _send_whapi_message(self, phone: str, message: str) -> Dict[str, Any]:
        """إرسال رسالة عبر Whapi.Cloud"""
        try:
            headers = {
                'Authorization': f"Bearer {self.session_data['api_key']}",
                'Content-Type': 'application/json'
            }
            
            data = {
                'to': phone,
                'body': message
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.session_data['base_url']}/messages/text",
                    headers=headers,
                    json=data,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    result = await resp.json()
                    
                    if resp.status == 200:
                        return {
                            'success': True,
                            'message': 'تم الإرسال بنجاح',
                            'response': result
                        }
                    else:
                        return {
                            'success': False,
                            'message': f'فشل الإرسال: {result.get("error", "خطأ غير معروف")}',
                            'response': result
                        }
        except Exception as e:
            return {
                'success': False,
                'message': f'خطأ في Whapi: {str(e)}'
            }
    
    async def _send_cloud_message(self, phone: str, message: str) -> Dict[str, Any]:
        """إرسال رسالة عبر WhatsApp Cloud API"""
        try:
            headers = {
                'Authorization': f"Bearer {self.session_data['token']}",
                'Content-Type': 'application/json'
            }
            
            data = {
                'messaging_product': 'whatsapp',
                'to': phone,
                'type': 'text',
                'text': {'body': message}
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.session_data['base_url']}/messages",
                    headers=headers,
                    json=data,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    result = await resp.json()
                    
                    if resp.status == 200:
                        return {
                            'success': True,
                            'message': 'تم الإرسال بنجاح',
                            'response': result
                        }
                    else:
                        return {
                            'success': False,
                            'message': f'فشل الإرسال: {result.get("error", "خطأ غير معروف")}',
                            'response': result
                        }
        except Exception as e:
            return {
                'success': False,
                'message': f'خطأ في Cloud API: {str(e)}'
            }
    
    async def _send_waha_message(self, phone: str, message: str) -> Dict[str, Any]:
        """إرسال رسالة عبر WAHA"""
        try:
            headers = {'Content-Type': 'application/json'}
            if self.session_data.get('token'):
                headers['Authorization'] = f"Bearer {self.session_data['token']}"
            
            data = {
                'chatId': phone,
                'text': message
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.session_data['base_url']}/api/sendText",
                    headers=headers,
                    json=data,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    result = await resp.json()
                    
                    if resp.status == 200:
                        return {
                            'success': True,
                            'message': 'تم الإرسال بنجاح',
                            'response': result
                        }
                    else:
                        return {
                            'success': False,
                            'message': f'فشل الإرسال: {result.get("error", "خطأ غير معروف")}',
                            'response': result
                        }
        except Exception as e:
            return {
                'success': False,
                'message': f'خطأ في WAHA: {str(e)}'
            }
    
    async def logout(self) -> bool:
        """تسجيل الخروج وحذف الجلسة"""
        try:
            if os.path.exists(self.session_file):
                os.remove(self.session_file)
            
            self.session_data = {}
            self.current_provider = None
            self.is_connected = False
            
            return True
        except Exception as e:
            print(f"❌ خطأ في تسجيل الخروج: {e}")
            return False
    
    def get_provider_info(self) -> Dict[str, Any]:
        """الحصول على معلومات المزود الحالي"""
        if not self.current_provider:
            return {
                'provider': None,
                'status': 'غير متصل',
                'info': 'لا يوجد اتصال مُعدّ'
            }
        
        provider_names = {
            'whapi': 'Whapi.Cloud',
            'cloud': 'WhatsApp Cloud API',
            'waha': 'WAHA'
        }
        
        return {
            'provider': self.current_provider,
            'provider_name': provider_names.get(self.current_provider, 'غير معروف'),
            'status': 'متصل' if self.is_connected else 'غير متصل',
            'info': f'مُعدّ باستخدام {provider_names.get(self.current_provider, "مزود غير معروف")}'
        }