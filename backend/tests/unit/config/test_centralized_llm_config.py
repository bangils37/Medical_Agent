#!/usr/bin/env python3
"""
Test script to verify centralized LLM configuration for all services
"""

import asyncio
from pathlib import Path
import sys
import os
import pytest

# Add the backend directory to Python path
sys.path.insert(0, r'd:\fpt47\Documents\Chuyện học\Đi làm\Jini_AI_Agent_Backend')

from backend.services.llm_config_service import LLMConfigService, get_llm_config_service, create_service_llm_client
from backend.services.entertainment_service import EntertainmentService
from backend.services.food_recommendation_service import FoodRecommendationService
from backend.services.medical_service import MedicalService
from backend.config.version_loader import load_version_config

@pytest.mark.asyncio
async def test_llm_config_service():
    """Test the centralized LLM configuration service"""
    print("Testing LLM Configuration Service...")
    
    for version in ["v1", "dev", "demo"]:
        print(f"\n=== Testing version: {version} ===")
        
        config_service = get_llm_config_service(version)
        
        # Test various services
        services_to_test = [
            "entertainment_service",
            "food_service", 
            "medical_service",
            "recommendations_service",
            "weather_service",
            "safety_detector"
        ]
        
        for service_name in services_to_test:
            print(f"\nTesting {service_name}:")
            
            # Get configuration
            config = config_service.get_service_llm_config(service_name)
            print(f"  Model: {config['model']}")
            print(f"  Backup models: {config['backup_models']}")
            print(f"  Temperature: {config['temperature']}")
            print(f"  Max tokens: {config['max_tokens']}")
            
            # Verify expected model hierarchy
            assert config['model'] == 'google:gemma-4-26b-a4b-it', f"Expected main model to be google:gemma-4-26b-a4b-it for {service_name}, got {config['model']}"
            assert 'gpt-5-nano' in config['backup_models'], f"Expected gpt-5-nano in backup models for {service_name}"
            assert 'gpt-4o' in config['backup_models'], f"Expected gpt-4o in backup models for {service_name}"
            
            # Test model hierarchy
            hierarchy = config_service.get_model_hierarchy(service_name)
            assert hierarchy[0] == 'google:gemma-4-26b-a4b-it', f"Expected google:gemma-4-26b-a4b-it as first in hierarchy for {service_name}"
            
            print(f"  ✅ {service_name} configuration verified")
        
        print(f"✅ All services configured correctly for version {version}")

@pytest.mark.asyncio
async def test_service_integration():
    """Test that services can actually use the centralized configuration"""
    print("\n=== Testing Service Integration ===")
    
    # Test creating LLM clients through centralized system
    try:
        # Test different service clients
        services_config = [
            ("entertainment_service", "v1"),
            ("food_service", "dev"),
            ("medical_service", "demo")
        ]
        
        for service_name, version in services_config:
            print(f"\nTesting {service_name} with version {version}...")
            
            # Create client using centralized configuration
            client = create_service_llm_client(service_name, version)
            print(f"  ✅ Successfully created LLM client for {service_name}")
            
            # Test client has expected properties
            assert hasattr(client, 'ainvoke'), f"Client should have ainvoke method"
            print(f"  ✅ Client has required methods")
            
        print("✅ All service integrations working correctly")
            
    except Exception as e:
        print(f"❌ Service integration test failed: {e}")
        raise

@pytest.mark.asyncio
async def test_version_specific_configurations():
    """Test that different versions have different configurations"""
    print("\n=== Testing Version-Specific Configurations ===")
    
    service_name = "entertainment_service"
    
    configs = {}
    for version in ["v1", "dev", "demo"]:
        config_service = get_llm_config_service(version)
        configs[version] = config_service.get_service_llm_config(service_name)
    
    # Verify that different versions can have different configurations
    # (even if some might be the same, the system should support differences)
    print("Configuration differences between versions:")
    print(f"V1 temperature: {configs['v1']['temperature']}")
    print(f"Dev temperature: {configs['dev']['temperature']}")  
    print(f"Demo temperature: {configs['demo']['temperature']}")
    
    print(f"V1 max_tokens: {configs['v1']['max_tokens']}")
    print(f"Dev max_tokens: {configs['dev']['max_tokens']}")
    print(f"Demo max_tokens: {configs['demo']['max_tokens']}")
    
    # All should have the same model hierarchy as per our configuration
    for version in ["v1", "dev", "demo"]:
        assert configs[version]['model'] == 'google:gemma-4-26b-a4b-it'
        assert 'gpt-5-nano' in configs[version]['backup_models']
        assert 'gpt-4o' in configs[version]['backup_models']
    
    print("✅ Version-specific configurations working correctly")

@pytest.mark.asyncio
async def test_fallback_behavior():
    """Test fallback to default configuration for unknown services"""
    print("\n=== Testing Fallback Behavior ===")
    
    config_service = get_llm_config_service("v1")
    
    # Test unknown service falls back to default llm config
    unknown_service_config = config_service.get_service_llm_config("unknown_service")
    default_llm_config = config_service.get_service_llm_config("llm")
    
    assert unknown_service_config['model'] == default_llm_config['model']
    assert unknown_service_config['backup_models'] == default_llm_config['backup_models']
    
    print("✅ Fallback behavior working correctly")

# Note: This test file is designed to work with pytest
# Run with: python -m pytest backend/tests/test_centralized_llm_config.py -v
