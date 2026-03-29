"""
腾讯云COS工具模块
用于大文件上传和存储
"""
import os
import json
import time
import io
from pathlib import Path
from typing import Optional, Tuple
from datetime import datetime

# 加载 .env 配置
env_path = Path(__file__).parent.parent / '.env'
if env_path.exists():
    with open(env_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line and '=' in line and not line.startswith('#'):
                key, val = line.split('=', 1)
                os.environ.setdefault(key, val)
try:
    from qcloud_cos import CosConfig
    from qcloud_cos import CosS3Client
except Exception as e:
    CosConfig = None
    CosS3Client = None

try:
    from qcloud_cos_sts import Sts as _QcloudCosSts
except Exception:
    try:
        from sts.sts import Sts as _QcloudCosSts
    except Exception:
        _QcloudCosSts = None

Sts = _QcloudCosSts
from backend.app.config import COS_SECRET_ID, COS_SECRET_KEY, COS_REGION, COS_BUCKET, COS_ENABLED, COS_PREFIX


class CosUploader:
    """COS上传器"""

    def __init__(self):
        has_required_config = bool(COS_SECRET_ID and COS_SECRET_KEY and COS_BUCKET and COS_REGION)
        self.enabled = bool(COS_ENABLED and has_required_config and CosConfig is not None and CosS3Client is not None)
        self.bucket = COS_BUCKET
        self.prefix = COS_PREFIX
        self._client = None

    @property
    def client(self):
        """延迟初始化COS客户端"""
        if self._client is None:
            config = CosConfig(
                SecretId=COS_SECRET_ID,
                SecretKey=COS_SECRET_KEY,
                Region=COS_REGION,
                Token=None,
                Scheme='https'
            )
            self._client = CosS3Client(config)
        return self._client

    def _get_cos_key(self, file_path: str) -> str:
        """生成COS存储路径"""
        # 移除开头的斜杠
        file_path = file_path.lstrip('/')
        return f"{self.prefix}{file_path}"

    def upload_file(self, local_file: str, cos_key: str) -> Tuple[bool, str, str]:
        """
        上传文件到COS

        Args:
            local_file: 本地文件路径
            cos_key: COS存储路径（不含前缀）

        Returns:
            (success, file_url, error_msg)
        """
        if not self.enabled:
            return False, "", "COS未启用"

        try:
            full_key = self._get_cos_key(cos_key)

            # 检查文件大小
            file_size = os.path.getsize(local_file)

            if file_size < 5 * 1024 * 1024:
                # 小文件直接上传
                self.client.upload_file(
                    Bucket=self.bucket,
                    LocalFilePath=local_file,
                    Key=full_key
                )
            else:
                # 大文件分片上传（最大支持48TB）
                self.client.upload_file(
                    Bucket=self.bucket,
                    LocalFilePath=local_file,
                    Key=full_key,
                    PartSize=10 * 1024 * 1024,  # 10MB分片
                    MAXThread=10
                )

            # 生成访问URL（公开访问桶）
            file_url = f"https://{self.bucket}.cos.{COS_REGION}.myqcloud.com/{full_key}"
            return True, file_url, ""

        except Exception as e:
            return False, "", str(e)

    def upload_fileobj(self, file_obj, cos_key: str, file_size: int) -> Tuple[bool, str, str]:
        """
        上传文件对象到COS

        Args:
            file_obj: 文件对象
            cos_key: COS存储路径
            file_size: 文件大小

        Returns:
            (success, file_url, error_msg)
        """
        if not self.enabled:
            return False, "", "COS未启用"

        try:
            full_key = self._get_cos_key(cos_key)

            self.client.put_object(
                Bucket=self.bucket,
                Body=file_obj,
                Key=full_key,
                ContentLength=str(file_size)
            )

            file_url = f"https://{self.bucket}.cos.{COS_REGION}.myqcloud.com/{full_key}"
            return True, file_url, ""

        except Exception as e:
            return False, "", str(e)

    def delete_file(self, cos_key: str) -> Tuple[bool, str]:
        """删除COS文件"""
        if not self.enabled:
            return False, "COS未启用"

        try:
            full_key = self._get_cos_key(cos_key)
            self.client.delete_object(
                Bucket=self.bucket,
                Key=full_key
            )
            return True, ""
        except Exception as e:
            return False, str(e)

    def get_temp_secret(self) -> dict:
        """
        获取临时凭证供前端直传COS（STS临时凭证）
        返回: 临时密钥信息，有过期时间限制
        """
        if not self.enabled:
            return {"enabled": False, "message": "COS未启用"}

        if Sts is None:
            return {
                "enabled": True,
                "secretId": COS_SECRET_ID,
                "secretKey": COS_SECRET_KEY,
                "sessionToken": "",
                "bucket": self.bucket,
                "region": COS_REGION,
                "prefix": self.prefix,
                "expiredTime": None,
                "startTime": None
            }

        try:
            bucket = self.bucket or ""
            appid = bucket.split("-")[-1] if "-" in bucket else ""
            base_prefix = str(self.prefix or "").lstrip("/")
            if base_prefix and not base_prefix.endswith("/"):
                base_prefix += "/"
            allowed_prefixes = [
                f"{base_prefix}resources/",
                f"{base_prefix}defense-materials/"
            ]

            sts = Sts({
                'secretId': COS_SECRET_ID,
                'secretKey': COS_SECRET_KEY,
                'bucket': self.bucket,
                'region': COS_REGION,
            })

            policy = {
                'version': '2.0',
                'statement': [{
                    'action': [
                        'name/cos:PutObject',
                        'name/cos:PostObject',
                    ],
                    'effect': 'allow',
                    'resource': [
                        *[f"qcs::cos:{COS_REGION}:uid/{appid}:prefix//{bucket}/{p}*" for p in allowed_prefixes]
                    ]
                }]
            }

            result = sts.get_credential(policy=policy, duration_seconds=3600)
            
            return {
                'enabled': True,
                'secretId': result['credentials']['tmpSecretId'],
                'secretKey': result['credentials']['tmpSecretKey'],
                'sessionToken': result['credentials']['sessionToken'],
                'bucket': self.bucket,
                'region': COS_REGION,
                'prefix': self.prefix,
                'expiredTime': result['expiredTime'],
                'startTime': result['startTime']
            }
        except Exception as e:
            return {
                "enabled": False,
                "message": str(e)
            }


# 全局上传器实例
cos_uploader = CosUploader()



def get_presigned_url(cos_key: str, expires: int = 3600) -> Tuple[bool, str, str]:
    """生成预签名下载URL"""
    if not cos_uploader.enabled:
        return False, '', 'COS未启用'
    
    try:
        # 确保 key 格式正确
        key = cos_key.lstrip('/')
        if not key.startswith(cos_uploader.prefix):
            key = cos_uploader.prefix + key
        
        # 使用SDK生成预签名URL
        url = cos_uploader.client.get_presigned_url(
            Bucket=cos_uploader.bucket,
            Key=key,
            Method='GET'
        )
        return True, url, ''
    except Exception as e:
        return False, '', str(e)


def get_cos_config() -> dict:
    """获取COS配置供前端使用"""
    return cos_uploader.get_temp_secret()


def upload_to_cos(local_file: str, cos_key: str) -> Tuple[bool, str, str]:
    """便捷上传函数"""
    return cos_uploader.upload_file(local_file, cos_key)


def upload_bytes_to_cos(content: bytes, cos_key: str) -> Tuple[bool, str, str]:
    if not cos_uploader.enabled:
        return False, "", "COS未启用"
    file_obj = io.BytesIO(content or b"")
    return cos_uploader.upload_fileobj(file_obj, cos_key, len(content or b""))


def get_accessible_url(url: str) -> str:
    """获取可访问的 URL，如果是 COS URL 则生成预签名链接"""
    if not url:
        return ""

    # 如果已经是 http 开头的 URL
    if url.startswith('http'):
        # 检查是否是 COS 的 URL（包含 .cos. 或来自 COS 配置）
        if '.cos.' in url or 'cos.' in url:
            # 尝试提取 COS key 并生成预签名 URL
            # COS URL 格式: https://bucket.cos.region.myqcloud.com/key
            try:
                # 从 URL 中提取 key 部分
                from urllib.parse import urlparse
                parsed = urlparse(url)
                # key 是路径部分，去除开头的 /
                cos_key = parsed.path.lstrip('/')
                if cos_key:
                    success, signed_url, _ = get_presigned_url(cos_key)
                    if success:
                        return signed_url
            except Exception:
                pass
        # 非 COS 的 URL 直接返回
        return url
    else:
        # 相对路径，尝试作为 COS key 处理
        success, signed_url, _ = get_presigned_url(url)
        if success:
            return signed_url
        return url


def convert_ppt_to_pdf(ppt_content: bytes, filename: str) -> Tuple[bool, bytes, str]:
    """将PPT转换为PDF

    Args:
        ppt_content: PPT文件的字节内容
        filename: 原始文件名

    Returns:
        (success, pdf_bytes, error_msg)
    """
    import subprocess
    import tempfile
    import os
    from pathlib import Path

    try:
        # 查找LibreOffice
        soffice = None
        candidates = [
            "C:/Program Files/LibreOffice/program/soffice.exe",
            "C:/Program Files (x86)/LibreOffice/program/soffice.exe",
        ]
        for candidate in candidates:
            if Path(candidate).exists():
                soffice = candidate
                break

        if not soffice:
            # 尝试从环境变量
            env_path = os.environ.get("SOFFICE_PATH", "").strip()
            if env_path:
                soffice = env_path

        if not soffice or not Path(soffice).exists():
            return False, b"", "LibreOffice未安装，无法转换PPT"

        # 创建临时目录
        tmp_dir = Path(tempfile.mkdtemp())
        tmp_ppt = tmp_dir / filename

        # 写入PPT文件
        with open(tmp_ppt, 'wb') as f:
            f.write(ppt_content)

        # 执行转换
        result = subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(tmp_dir), str(tmp_ppt)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120  # 2分钟超时
        )

        if result.returncode != 0:
            return False, b"", f"转换失败: {result.stderr.decode('utf-8', errors='ignore')}"

        # 读取PDF文件
        pdf_path = tmp_dir / f"{Path(filename).stem}.pdf"
        if not pdf_path.exists():
            return False, b"", "转换后PDF文件未生成"

        with open(pdf_path, 'rb') as f:
            pdf_bytes = f.read()

        # 清理临时文件
        try:
            import shutil
            shutil.rmtree(tmp_dir)
        except Exception:
            pass

        return True, pdf_bytes, ""

    except subprocess.TimeoutExpired:
        return False, b"", "转换超时"
    except Exception as e:
        return False, b"", str(e)
