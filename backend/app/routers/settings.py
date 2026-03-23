"""
系统设置 API 路由
提供 API Key 的动态配置管理
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, Dict, Any
from app.database import get_db
from app.models.models import SystemSettings
from app.schemas.schemas import ApiResponse
from loguru import logger
from datetime import datetime

router = APIRouter(prefix="/api/settings", tags=["settings"])


# 设置键名常量
SETTING_KEYS = {
    "SERPAPI_KEY": "SerpApi API Key (Google Scholar 爬虫)",
    "GLM_API_KEY": "GLM-5 大模型 API Key",
    "GLM_BASE_URL": "GLM-5 API 基础 URL",
    "GLM_MODEL": "GLM-5 模型名称",
    "SEMANTIC_SCHOLAR_KEY": "Semantic Scholar API Key (可选)",
}


class SettingUpdate(BaseModel):
    """设置更新请求模型"""
    key: str
    value: str


class BatchSettingsUpdate(BaseModel):
    """批量设置更新请求模型"""
    settings: Dict[str, str]


class SettingResponse(BaseModel):
    """设置响应模型"""
    key: str
    value: str
    description: Optional[str] = None
    updated_at: Optional[datetime] = None


def get_setting_value(db: Session, key: str) -> Optional[str]:
    """从数据库获取设置值"""
    setting = db.query(SystemSettings).filter(SystemSettings.setting_key == key).first()
    return setting.setting_value if setting else None


def set_setting_value(db: Session, key: str, value: str, description: str = None) -> SystemSettings:
    """设置数据库中的值"""
    setting = db.query(SystemSettings).filter(SystemSettings.setting_key == key).first()
    if setting:
        setting.setting_value = value
        setting.updated_at = datetime.utcnow()
        if description:
            setting.description = description
    else:
        setting = SystemSettings(
            setting_key=key,
            setting_value=value,
            description=description or SETTING_KEYS.get(key, "")
        )
        db.add(setting)
    db.commit()
    db.refresh(setting)
    return setting


def get_effective_settings() -> Dict[str, str]:
    """获取当前生效的所有设置（合并环境变量和数据库配置）"""
    from app.config import settings as app_settings
    
    return {
        "SERPAPI_KEY": getattr(app_settings, 'SERPAPI_KEY', '') or '',
        "GLM_API_KEY": getattr(app_settings, 'GLM_API_KEY', '') or '',
        "GLM_BASE_URL": getattr(app_settings, 'GLM_BASE_URL', 'https://aihub.arcsysu.cn/v1'),
        "GLM_MODEL": getattr(app_settings, 'GLM_MODEL', 'glm-5'),
        "SEMANTIC_SCHOLAR_KEY": getattr(app_settings, 'SEMANTIC_SCHOLAR_KEY', '') or '',
    }


@router.get("", response_model=ApiResponse)
async def get_all_settings(db: Session = Depends(get_db)):
    """
    获取所有系统设置
    返回数据库中的设置值，如果数据库中没有则返回环境变量中的值
    """
    try:
        settings_list = []
        
        for key, description in SETTING_KEYS.items():
            # 优先从数据库获取
            db_value = get_setting_value(db, key)
            
            # 如果数据库中没有，尝试从环境变量获取
            if db_value is None:
                from app.config import settings as app_settings
                env_value = getattr(app_settings, key, None)
                if env_value:
                    db_value = env_value
            
            # 获取更新时间
            setting_record = db.query(SystemSettings).filter(SystemSettings.setting_key == key).first()
            updated_at = setting_record.updated_at if setting_record else None
            
            settings_list.append({
                "key": key,
                "value": db_value or "",
                "description": description,
                "updated_at": updated_at.isoformat() if updated_at else None,
                "is_configured": bool(db_value)
            })
        
        return ApiResponse(
            code=200,
            message="获取系统设置成功",
            data={"settings": settings_list}
        )
    except Exception as e:
        logger.error(f"获取系统设置失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{key}", response_model=ApiResponse)
async def get_setting(key: str, db: Session = Depends(get_db)):
    """获取单个设置项"""
    try:
        if key not in SETTING_KEYS:
            raise HTTPException(status_code=400, detail=f"未知的设置项: {key}")
        
        value = get_setting_value(db, key)
        
        # 如果数据库中没有，尝试从环境变量获取
        if value is None:
            from app.config import settings as app_settings
            value = getattr(app_settings, key, None)
        
        return ApiResponse(
            code=200,
            message="获取设置成功",
            data={
                "key": key,
                "value": value or "",
                "description": SETTING_KEYS.get(key, ""),
                "is_configured": bool(value)
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取设置失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{key}", response_model=ApiResponse)
async def update_setting(key: str, value: str = "", db: Session = Depends(get_db)):
    """更新单个设置项"""
    try:
        if key not in SETTING_KEYS:
            raise HTTPException(status_code=400, detail=f"未知的设置项: {key}")
        
        setting = set_setting_value(db, key, value, SETTING_KEYS[key])
        
        logger.info(f"系统设置已更新: {key} = {'***' if value else '(空)'}")
        
        return ApiResponse(
            code=200,
            message="设置更新成功",
            data={
                "key": key,
                "value": "***" if value else "",
                "description": SETTING_KEYS[key],
                "updated_at": setting.updated_at.isoformat()
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新设置失败: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch", response_model=ApiResponse)
async def batch_update_settings(request: BatchSettingsUpdate, db: Session = Depends(get_db)):
    """批量更新设置"""
    try:
        updated = []
        errors = []
        
        for key, value in request.settings.items():
            if key not in SETTING_KEYS:
                errors.append(f"未知的设置项: {key}")
                continue
            
            set_setting_value(db, key, value, SETTING_KEYS[key])
            updated.append(key)
        
        if errors:
            return ApiResponse(
                code=207,  # Multi-Status
                message=f"部分设置更新成功，{len(errors)} 个失败",
                data={
                    "updated": updated,
                    "errors": errors
                }
            )
        
        logger.info(f"批量更新了 {len(updated)} 个系统设置")
        
        return ApiResponse(
            code=200,
            message=f"成功更新 {len(updated)} 个设置",
            data={"updated": updated}
        )
    except Exception as e:
        logger.error(f"批量更新设置失败: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{key}", response_model=ApiResponse)
async def delete_setting(key: str, db: Session = Depends(get_db)):
    """删除设置项（恢复为环境变量默认值）"""
    try:
        if key not in SETTING_KEYS:
            raise HTTPException(status_code=400, detail=f"未知的设置项: {key}")
        
        setting = db.query(SystemSettings).filter(SystemSettings.setting_key == key).first()
        if setting:
            db.delete(setting)
            db.commit()
            logger.info(f"已删除设置项: {key}")
        
        return ApiResponse(
            code=200,
            message="设置已删除，将使用环境变量默认值",
            data={"key": key}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除设置失败: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/check", response_model=ApiResponse)
async def check_api_status(db: Session = Depends(get_db)):
    """
    检查各 API 的配置状态
    返回每个 API 是否已正确配置
    """
    try:
        status = {}
        
        # 检查 SerpApi
        serpapi_key = get_setting_value(db, "SERPAPI_KEY")
        if not serpapi_key:
            from app.config import settings as app_settings
            serpapi_key = getattr(app_settings, 'SERPAPI_KEY', None)
        status["serpapi"] = {
            "configured": bool(serpapi_key),
            "name": "Google Scholar (SerpApi)",
            "required": False,
            "description": "用于获取 Google Scholar 引用数据"
        }
        
        # 检查 GLM-5
        glm_key = get_setting_value(db, "GLM_API_KEY")
        if not glm_key:
            from app.config import settings as app_settings
            glm_key = getattr(app_settings, 'GLM_API_KEY', None)
        status["glm"] = {
            "configured": bool(glm_key),
            "name": "GLM-5 大模型",
            "required": True,
            "description": "用于 AI 智能分析功能"
        }
        
        # 检查 Semantic Scholar
        semantic_key = get_setting_value(db, "SEMANTIC_SCHOLAR_KEY")
        if not semantic_key:
            from app.config import settings as app_settings
            semantic_key = getattr(app_settings, 'SEMANTIC_SCHOLAR_KEY', None)
        status["semantic_scholar"] = {
            "configured": True,  # Semantic Scholar 免费 API 不需要 Key
            "name": "Semantic Scholar",
            "required": False,
            "description": "免费学术 API，无需配置即可使用"
        }
        
        # 计算总体状态
        all_required_configured = all(
            s["configured"] for s in status.values() if s["required"]
        )
        
        return ApiResponse(
            code=200,
            message="API 状态检查完成",
            data={
                "status": status,
                "all_required_configured": all_required_configured,
                "ready_for_use": all_required_configured
            }
        )
    except Exception as e:
        logger.error(f"检查 API 状态失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))