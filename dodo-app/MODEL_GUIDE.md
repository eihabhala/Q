# DoDo AI Model Integration Guide

## Overview

DoDo supports multiple AI providers and models, giving you flexibility to choose the best model for your specific needs. This guide covers all supported models, their capabilities, and how to configure them.

## Supported Providers

### 1. OpenAI
**Requirements**: OpenAI API key
**Models**:
- `gpt-4o`: Most advanced with vision capabilities
- `gpt-4o-mini`: Fast and cost-effective
- `gpt-3.5-turbo`: Budget-friendly option

### 2. Anthropic (Claude)
**Requirements**: Anthropic API key
**Models**:
- `claude-3-5-sonnet-20241022`: Latest with superior reasoning
- `claude-3-opus-20240229`: Most powerful for complex tasks
- `claude-3-sonnet-20240229`: Balanced performance
- `claude-3-haiku-20240307`: Fast and lightweight

### 3. Google (Gemini)
**Requirements**: Google AI API key
**Models**:
- `gemini-1.5-pro`: Massive 2M token context window
- `gemini-1.5-flash`: Fast with 1M token context
- `gemini-pro`: Standard model

### 4. Ollama (Local Models)
**Requirements**: Ollama installed locally
**Models**:
- `llama3.2`: Latest Llama with 128k context
- `llama3.1`: Previous version with large context
- `codellama`: Specialized for programming
- `mistral`: Efficient 7B parameter model
- `phi3`: Microsoft's compact model
- `qwen2.5`: Multilingual capabilities

### 5. Hugging Face
**Requirements**: Hugging Face API key
**Models**:
- `microsoft/DialoGPT-medium`: Conversational AI
- `bigcode/starcoder2-15b`: Code generation

## Configuration

### Environment Variables (.env)
```bash
# Required for respective providers
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key
GOOGLE_API_KEY=your_google_key
HUGGINGFACE_API_KEY=your_hf_key

# Ollama configuration
LOCAL_MODEL_ENDPOINT=http://localhost:11434
LOCAL_MODEL_NAME=llama3.2
```

### JSON Configuration (config.json)
```json
{
  "OPENAI_API_KEY": "your_key",
  "ANTHROPIC_API_KEY": "your_key",
  "GOOGLE_API_KEY": "your_key",
  "HUGGINGFACE_API_KEY": "your_key",
  "default_model": "gpt-4o-mini",
  "model_preferences": {
    "general": "gpt-4o-mini",
    "complex": "claude-3-5-sonnet-20241022",
    "fast": "gemini-1.5-flash",
    "local": "llama3.2",
    "analysis": "claude-3-opus-20240229",
    "code": "codellama"
  }
}
```

## Model Selection Guide

### By Use Case

| Use Case | Recommended Model | Why |
|----------|------------------|-----|
| General commands | `gpt-4o-mini` | Fast, reliable, cost-effective |
| Complex analysis | `claude-3-5-sonnet-20241022` | Superior reasoning |
| Quick responses | `gemini-1.5-flash` | Fastest response times |
| Code generation | `codellama` | Specialized for programming |
| Large documents | `gemini-1.5-pro` | 2M token context |
| Privacy/offline | `llama3.2` | Runs locally |
| Creative tasks | `claude-3-opus-20240229` | Best for creative work |
| Budget-conscious | `gpt-3.5-turbo` | Lowest cost |

### By Performance Characteristics

| Model | Speed | Quality | Cost | Context |
|-------|-------|---------|------|---------|
| `gpt-4o-mini` | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 128k |
| `claude-3-5-sonnet` | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | 200k |
| `gemini-1.5-flash` | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ | 1M |
| `llama3.2` | ⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 128k |

## Local Model Setup (Ollama)

### Installation
```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull models
ollama pull llama3.2
ollama pull codellama
ollama pull mistral
ollama pull phi3
```

### Verification
```bash
# Test model availability
python test_models.py

# List installed models
ollama list
```

## API Key Setup

### OpenAI
1. Visit https://platform.openai.com/api-keys
2. Create new API key
3. Add to `.env` or `config.json`

### Anthropic
1. Visit https://console.anthropic.com/
2. Generate API key
3. Add to configuration

### Google AI
1. Visit https://makersuite.google.com/app/apikey
2. Create API key
3. Add to configuration

### Hugging Face
1. Visit https://huggingface.co/settings/tokens
2. Create access token
3. Add to configuration

## Testing Models

Run the test script to verify your setup:
```bash
python test_models.py
```

This will:
- Check API key configuration
- Test model availability
- Verify command generation
- Show performance metrics

## Model Switching

### In Enhanced CLI
```bash
# Start with specific model
python enhanced_main.py --model claude-3-5-sonnet-20241022

# Switch models during session
:model gpt-4o-mini
:model gemini-1.5-flash
```

### Programmatic Selection
```python
from model_manager import ModelManager
from config_manager import ConfigManager

config = ConfigManager()
models = ModelManager(config)

# Get recommendation
model = models.get_recommended_model('complex')

# Generate command
command, metadata = models.generate_command(
    "analyze this log file", 
    model,
    context={'current_directory': '/var/log'}
)
```

## Troubleshooting

### Common Issues

1. **API Key Errors**
   - Verify keys in `.env` or `config.json`
   - Check key permissions and quotas

2. **Ollama Connection Failed**
   - Ensure Ollama is running: `ollama serve`
   - Check endpoint: `http://localhost:11434`

3. **Model Not Found**
   - Pull model: `ollama pull model_name`
   - Check available models: `ollama list`

4. **Rate Limiting**
   - Reduce concurrent requests in config
   - Add delays between requests

### Debug Mode
```bash
# Enable debug logging
export LOG_LEVEL=DEBUG
python enhanced_main.py
```

## Performance Optimization

### Caching
Enable response caching for repeated queries:
```json
{
  "performance": {
    "cache_enabled": true,
    "cache_expiry": 3600
  }
}
```

### Rate Limiting
Configure request limits:
```json
{
  "performance": {
    "rate_limit": 60,
    "concurrent_requests": 5
  }
}
```

### Model Selection Strategy
- Use fast models for simple commands
- Reserve powerful models for complex tasks
- Prefer local models for privacy-sensitive operations
- Consider cost for high-volume usage

## Contributing

To add support for new models:
1. Update `model_manager.py` with new provider
2. Add model definitions to `get_available_models()`
3. Implement generation method
4. Update configuration templates
5. Add tests and documentation