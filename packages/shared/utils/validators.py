"""
数据验证工具
包含GraphQL响应验证、球员数据验证等功能
"""

import re
from typing import Any, Dict, List, Optional, Union, Type
from datetime import datetime, date
from dataclasses import dataclass
import logging


@dataclass
class ValidationError:
    """验证错误信息"""
    field: str
    message: str
    value: Any = None


class ValidationException(Exception):
    """验证异常"""
    def __init__(self, errors: List[ValidationError]):
        self.errors = errors
        message = f"Validation failed with {len(errors)} errors: " + "; ".join(
            f"{err.field}: {err.message}" for err in errors
        )
        super().__init__(message)


class DataValidator:
    """数据验证器基类"""
    
    def __init__(self, strict: bool = True):
        self.strict = strict
        self.logger = logging.getLogger(__name__)
        self.errors: List[ValidationError] = []
    
    def add_error(self, field: str, message: str, value: Any = None):
        """添加验证错误"""
        error = ValidationError(field=field, message=message, value=value)
        self.errors.append(error)
        if self.strict:
            self.logger.error(f"Validation error - {field}: {message} (value: {value})")
        else:
            self.logger.warning(f"Validation warning - {field}: {message} (value: {value})")
    
    def is_valid(self) -> bool:
        """检查是否通过验证"""
        return len(self.errors) == 0
    
    def get_errors(self) -> List[ValidationError]:
        """获取所有验证错误"""
        return self.errors.copy()
    
    def raise_if_invalid(self):
        """如果验证失败则抛出异常"""
        if not self.is_valid():
            raise ValidationException(self.errors)
    
    def reset(self):
        """重置验证器状态"""
        self.errors.clear()


def validate_graphql_response(response_data: Dict[str, Any]) -> bool:
    """
    验证GraphQL响应格式
    
    Args:
        response_data: GraphQL响应数据
        
    Returns:
        True if valid
        
    Raises:
        ValidationException if invalid
    """
    validator = DataValidator(strict=True)
    
    # 检查基本结构
    if not isinstance(response_data, dict):
        validator.add_error("response", "Response must be a dictionary", response_data)
        validator.raise_if_invalid()
    
    # 检查必需字段
    has_data = "data" in response_data
    has_errors = "errors" in response_data
    
    if not has_data and not has_errors:
        validator.add_error("response", "Response must contain 'data' or 'errors' field")
    
    # 验证数据字段
    if has_data:
        data = response_data["data"]
        if data is not None and not isinstance(data, dict):
            validator.add_error("data", "Data field must be a dictionary or null", data)
    
    # 验证错误字段
    if has_errors:
        errors = response_data["errors"]
        if not isinstance(errors, list):
            validator.add_error("errors", "Errors field must be a list", errors)
        else:
            for i, error in enumerate(errors):
                if not isinstance(error, dict):
                    validator.add_error(f"errors[{i}]", "Error must be a dictionary", error)
                elif "message" not in error:
                    validator.add_error(f"errors[{i}]", "Error must contain 'message' field", error)
    
    # 验证扩展字段
    if "extensions" in response_data:
        extensions = response_data["extensions"]
        if not isinstance(extensions, dict):
            validator.add_error("extensions", "Extensions field must be a dictionary", extensions)
    
    validator.raise_if_invalid()
    return True


class PlayerDataValidator(DataValidator):
    """球员数据验证器"""
    
    # 有效位置列表
    VALID_POSITIONS = {
        "GK", "DEF", "MID", "FWD",  # 简化位置
        "GOALKEEPER", "DEFENDER", "MIDFIELDER", "FORWARD",  # 完整位置
        "CB", "RB", "LB", "RWB", "LWB",  # 后卫细分
        "CDM", "CM", "CAM", "RM", "LM",  # 中场细分
        "CF", "ST", "RW", "LW"  # 前锋细分
    }
    
    # 有效稀有度
    VALID_RARITIES = {"COMMON", "LIMITED", "RARE", "SUPER_RARE", "UNIQUE"}
    
    def validate_player_basic_info(self, player_data: Dict[str, Any]) -> bool:
        """验证球员基础信息"""
        self.reset()
        
        # 必需字段检查
        required_fields = ["id", "slug", "displayName"]
        for field in required_fields:
            if field not in player_data:
                self.add_error(field, f"Required field '{field}' is missing")
            elif not player_data[field]:
                self.add_error(field, f"Required field '{field}' is empty or null")
        
        # ID格式验证
        if "id" in player_data:
            player_id = player_data["id"]
            if not isinstance(player_id, str) or not player_id.strip():
                self.add_error("id", "Player ID must be a non-empty string", player_id)
        
        # Slug格式验证
        if "slug" in player_data:
            slug = player_data["slug"]
            if not isinstance(slug, str):
                self.add_error("slug", "Player slug must be a string", slug)
            elif not re.match(r'^[a-z0-9-]+$', slug):
                self.add_error("slug", "Player slug must contain only lowercase letters, numbers and hyphens", slug)
        
        # 显示名称验证
        if "displayName" in player_data:
            display_name = player_data["displayName"]
            if not isinstance(display_name, str):
                self.add_error("displayName", "Display name must be a string", display_name)
            elif len(display_name.strip()) == 0:
                self.add_error("displayName", "Display name cannot be empty")
            elif len(display_name) > 100:
                self.add_error("displayName", "Display name is too long (max 100 characters)", display_name)
        
        # 年龄验证
        if "age" in player_data:
            age = player_data["age"]
            if age is not None:
                if not isinstance(age, int) or age < 15 or age > 50:
                    self.add_error("age", "Age must be an integer between 15 and 50", age)
        
        # U23状态验证
        if "u23Eligible" in player_data:
            u23_eligible = player_data["u23Eligible"]
            if not isinstance(u23_eligible, bool):
                self.add_error("u23Eligible", "u23Eligible must be a boolean", u23_eligible)
            
            # 如果有年龄信息，检查一致性
            if "age" in player_data and player_data["age"] is not None:
                age = player_data["age"]
                if u23_eligible and age > 23:
                    self.add_error("u23Eligible", f"Player aged {age} cannot be u23Eligible", 
                                 {"age": age, "u23Eligible": u23_eligible})
        
        return self.is_valid()
    
    def validate_position_data(self, player_data: Dict[str, Any]) -> bool:
        """验证球员位置信息"""
        position_fields = ["position", "anyPositions", "cardPositions"]
        
        for field in position_fields:
            if field in player_data:
                positions = player_data[field]
                if positions is not None:
                    if isinstance(positions, str):
                        positions = [positions]
                    elif not isinstance(positions, list):
                        self.add_error(field, f"{field} must be a string or list of strings", positions)
                        continue
                    
                    for pos in positions:
                        if not isinstance(pos, str):
                            self.add_error(field, f"Position must be a string: {pos}", pos)
                        elif pos not in self.VALID_POSITIONS:
                            self.add_error(field, f"Invalid position: {pos}", pos)
        
        return self.is_valid()
    
    def validate_club_data(self, club_data: Dict[str, Any]) -> bool:
        """验证俱乐部信息"""
        if not club_data:
            return True  # 俱乐部信息可选
        
        # 基础字段检查
        if "name" not in club_data or not club_data["name"]:
            self.add_error("club.name", "Club name is required")
        
        if "slug" in club_data:
            slug = club_data["slug"]
            if slug and not re.match(r'^[a-z0-9-]+$', slug):
                self.add_error("club.slug", "Club slug format invalid", slug)
        
        return self.is_valid()
    
    def validate_price_data(self, price_data: Dict[str, Any]) -> bool:
        """验证价格信息"""
        if "price" in price_data:
            price = price_data["price"]
            if price is not None:
                if not isinstance(price, (int, float)) or price < 0:
                    self.add_error("price", "Price must be a non-negative number", price)
        
        if "currency" in price_data:
            currency = price_data["currency"]
            if currency and currency not in ["ETH", "USD", "EUR"]:
                self.add_error("currency", "Invalid currency", currency)
        
        if "timestamp" in price_data:
            timestamp = price_data["timestamp"]
            if timestamp:
                try:
                    # 尝试解析时间戳
                    if isinstance(timestamp, str):
                        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                    elif isinstance(timestamp, (int, float)):
                        datetime.fromtimestamp(timestamp)
                except (ValueError, OSError) as e:
                    self.add_error("timestamp", f"Invalid timestamp format: {e}", timestamp)
        
        return self.is_valid()
    
    def validate_complete_player(self, player_data: Dict[str, Any]) -> bool:
        """验证完整球员数据"""
        self.reset()
        
        # 验证各个部分
        self.validate_player_basic_info(player_data)
        self.validate_position_data(player_data)
        
        # 验证俱乐部信息
        if "activeClub" in player_data:
            self.validate_club_data(player_data["activeClub"])
        
        # 验证价格信息
        price_fields = ["cardPrice", "limitedPrice", "rarePrice", "superRarePrice", "uniquePrice"]
        for field in price_fields:
            if field in player_data and player_data[field] is not None:
                # 如果是简单数值，转换为价格对象格式
                price_value = player_data[field]
                if isinstance(price_value, (int, float)):
                    price_data = {"price": price_value, "currency": "ETH"}
                else:
                    price_data = price_value
                
                if isinstance(price_data, dict):
                    self.validate_price_data(price_data)
        
        # 验证统计信息
        stat_fields = ["appearances", "averageScore", "lastFifteenSo5Appearances"]
        for field in stat_fields:
            if field in player_data:
                value = player_data[field]
                if value is not None:
                    if field == "averageScore":
                        if not isinstance(value, (int, float)) or not (0 <= value <= 100):
                            self.add_error(field, "Average score must be between 0 and 100", value)
                    else:
                        if not isinstance(value, int) or value < 0:
                            self.add_error(field, f"{field} must be a non-negative integer", value)
        
        return self.is_valid()


class TokenPriceValidator(DataValidator):
    """代币价格数据验证器"""
    
    def validate_price_history(self, price_history: List[Dict[str, Any]]) -> bool:
        """验证价格历史数据"""
        self.reset()
        
        if not isinstance(price_history, list):
            self.add_error("price_history", "Price history must be a list", price_history)
            return False
        
        for i, price_record in enumerate(price_history):
            if not isinstance(price_record, dict):
                self.add_error(f"price_history[{i}]", "Price record must be a dictionary", price_record)
                continue
            
            # 验证必需字段
            required_fields = ["price", "timestamp"]
            for field in required_fields:
                if field not in price_record:
                    self.add_error(f"price_history[{i}].{field}", f"Required field '{field}' missing")
            
            # 验证价格
            if "price" in price_record:
                price = price_record["price"]
                if not isinstance(price, (int, float)) or price < 0:
                    self.add_error(f"price_history[{i}].price", "Price must be non-negative number", price)
            
            # 验证稀有度
            if "rarity" in price_record:
                rarity = price_record["rarity"]
                if rarity and rarity not in PlayerDataValidator.VALID_RARITIES:
                    self.add_error(f"price_history[{i}].rarity", "Invalid rarity", rarity)
        
        return self.is_valid()


# 便捷验证函数

def validate_player_data(player_data: Dict[str, Any], strict: bool = True) -> bool:
    """验证球员数据的便捷函数"""
    validator = PlayerDataValidator(strict=strict)
    return validator.validate_complete_player(player_data)


def validate_price_data(price_data: Dict[str, Any], strict: bool = True) -> bool:
    """验证价格数据的便捷函数"""
    validator = DataValidator(strict=strict)
    return validator.is_valid()  # 这里可以添加具体的价格验证逻辑


def get_validation_errors(player_data: Dict[str, Any]) -> List[ValidationError]:
    """获取球员数据验证错误"""
    validator = PlayerDataValidator(strict=False)
    validator.validate_complete_player(player_data)
    return validator.get_errors()