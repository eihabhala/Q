#!/usr/bin/env python3
"""
Test script for all AI model integrations in DoDo
"""

import os
import sys
from config_manager import ConfigManager
from model_manager import ModelManager

def test_model_availability():
    """Test which models are available based on configuration"""
    print("🔍 Testing Model Availability")
    print("=" * 50)
    
    config = ConfigManager()
    model_manager = ModelManager(config)
    
    available_models = model_manager.get_available_models()
    
    for provider, models in available_models.items():
        print(f"\n📡 {provider.upper()} Provider:")
        if models:
            for model in models:
                print(f"  ✅ {model['name']} ({model['id']})")
                print(f"     {model['description']}")
        else:
            print(f"  ❌ No models available (check API key)")
    
    return available_models

def test_model_generation(model_manager, available_models):
    """Test command generation with available models"""
    print("\n🧪 Testing Command Generation")
    print("=" * 50)
    
    test_prompt = "list all files in the current directory"
    
    for provider, models in available_models.items():
        if not models:
            continue
            
        print(f"\n📡 Testing {provider.upper()} models:")
        
        for model in models[:2]:  # Test first 2 models per provider
            model_id = model['id']
            try:
                print(f"  🔄 Testing {model['name']}...")
                command, metadata = model_manager.generate_command(
                    test_prompt, 
                    model_id,
                    context={'current_directory': '/tmp'}
                )
                print(f"  ✅ Generated: {command}")
                print(f"     Duration: {metadata['duration']:.2f}s")
            except Exception as e:
                print(f"  ❌ Failed: {str(e)}")

def test_local_models(model_manager):
    """Test local model availability"""
    print("\n🏠 Testing Local Models (Ollama)")
    print("=" * 50)
    
    try:
        local_models = model_manager.get_available_local_models()
        if local_models:
            print("  ✅ Available local models:")
            for model in local_models:
                print(f"    - {model}")
        else:
            print("  ⚠️  No local models found. Install with:")
            print("    ollama pull llama3.2")
            print("    ollama pull codellama")
    except Exception as e:
        print(f"  ❌ Ollama not available: {e}")
        print("  💡 Install Ollama: https://ollama.ai/")

def main():
    """Main test function"""
    print("🚀 DoDo AI Model Integration Test")
    print("=" * 50)
    
    try:
        # Test model availability
        available_models = test_model_availability()
        
        if not any(available_models.values()):
            print("\n❌ No models available. Please configure API keys in config.json or .env")
            return
        
        # Initialize model manager
        config = ConfigManager()
        model_manager = ModelManager(config)
        
        # Test command generation
        test_model_generation(model_manager, available_models)
        
        # Test local models
        test_local_models(model_manager)
        
        # Show recommendations
        print("\n💡 Model Recommendations")
        print("=" * 50)
        task_types = ['general', 'complex', 'fast', 'local', 'analysis', 'code']
        for task in task_types:
            recommended = model_manager.get_recommended_model(task)
            print(f"  {task.capitalize()}: {recommended}")
        
        print("\n✅ Model integration test completed!")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()