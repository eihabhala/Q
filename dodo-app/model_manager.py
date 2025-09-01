import openai
import requests
import json
import logging
from typing import Dict, List, Optional, Tuple
from openai import OpenAI
from datetime import datetime

class ModelManager:
    """Advanced AI model management supporting multiple providers"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.clients = {}
        self.model_stats = {}
        self._initialize_clients()
        
    def _initialize_clients(self):
        """Initialize AI clients for different providers"""
        
        # OpenAI
        openai_key = self.config.get('OPENAI_API_KEY')
        if openai_key:
            self.clients['openai'] = OpenAI(api_key=openai_key)
        
        # Anthropic (Claude) - placeholder for future implementation
        anthropic_key = self.config.get('ANTHROPIC_API_KEY')
        if anthropic_key:
            # self.clients['anthropic'] = AnthropicClient(api_key=anthropic_key)
            pass
        
        # Google (Gemini) - placeholder for future implementation
        google_key = self.config.get('GOOGLE_API_KEY')
        if google_key:
            # self.clients['google'] = GoogleClient(api_key=google_key)
            pass
    
    def get_available_models(self) -> Dict[str, List[Dict]]:
        """Get all available models organized by provider"""
        models = {
            'openai': [
                {
                    'id': 'gpt-4o-mini',
                    'name': 'GPT-4o Mini',
                    'description': 'Fast and efficient GPT-4 variant for general commands',
                    'context_length': 128000,
                    'cost_per_1k_tokens': 0.00015,
                    'capabilities': ['text', 'code', 'reasoning']
                },
                {
                    'id': 'gpt-4o',
                    'name': 'GPT-4o',
                    'description': 'Most advanced OpenAI model with multimodal capabilities',
                    'context_length': 128000,
                    'cost_per_1k_tokens': 0.005,
                    'capabilities': ['text', 'code', 'reasoning', 'vision']
                },
                {
                    'id': 'gpt-3.5-turbo',
                    'name': 'GPT-3.5 Turbo',
                    'description': 'Fast and cost-effective for simple commands',
                    'context_length': 4096,
                    'cost_per_1k_tokens': 0.0005,
                    'capabilities': ['text', 'code']
                }
            ],
            'anthropic': [
                {
                    'id': 'claude-3-haiku',
                    'name': 'Claude 3 Haiku',
                    'description': 'Fast and lightweight Claude model',
                    'context_length': 200000,
                    'cost_per_1k_tokens': 0.00025,
                    'capabilities': ['text', 'code', 'reasoning']
                },
                {
                    'id': 'claude-3-sonnet',
                    'name': 'Claude 3 Sonnet',
                    'description': 'Balanced performance and capability',
                    'context_length': 200000,
                    'cost_per_1k_tokens': 0.003,
                    'capabilities': ['text', 'code', 'reasoning', 'analysis']
                }
            ],
            'local': [
                {
                    'id': 'llama2',
                    'name': 'Llama 2',
                    'description': 'Local open-source model via Ollama',
                    'context_length': 4096,
                    'cost_per_1k_tokens': 0.0,
                    'capabilities': ['text', 'code']
                }
            ]
        }
        
        # Filter by available clients
        available_models = {}
        for provider, provider_models in models.items():
            if provider in self.clients or provider == 'local':
                available_models[provider] = provider_models
        
        return available_models
    
    def generate_command(self, prompt: str, model_id: str, context: Dict = None) -> Tuple[str, Dict]:
        """Generate command using specified model"""
        start_time = datetime.now()
        
        try:
            # Determine provider from model ID
            provider = self._get_provider_from_model(model_id)
            
            if provider == 'openai':
                command = self._generate_openai_command(prompt, model_id, context)
            elif provider == 'anthropic':
                command = self._generate_anthropic_command(prompt, model_id, context)
            elif provider == 'local':
                command = self._generate_local_command(prompt, model_id, context)
            else:
                raise ValueError(f"Unsupported model: {model_id}")
            
            # Record statistics
            duration = (datetime.now() - start_time).total_seconds()
            self._record_model_stats(model_id, True, duration, len(prompt), len(command))
            
            return command, {
                'provider': provider,
                'model': model_id,
                'duration': duration,
                'success': True
            }
            
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            self._record_model_stats(model_id, False, duration, len(prompt), 0)
            
            raise Exception(f"Model generation failed: {str(e)}")
    
    def _generate_openai_command(self, prompt: str, model_id: str, context: Dict) -> str:
        """Generate command using OpenAI models"""
        client = self.clients.get('openai')
        if not client:
            raise ValueError("OpenAI client not available")
        
        system_prompt = self._build_system_prompt(context)
        
        response = client.chat.completions.create(
            model=model_id,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.1
        )
        
        return response.choices[0].message.content.strip()
    
    def _generate_anthropic_command(self, prompt: str, model_id: str, context: Dict) -> str:
        """Generate command using Anthropic Claude (placeholder)"""
        # TODO: Implement Anthropic API integration
        raise NotImplementedError("Anthropic integration coming soon")
    
    def _generate_local_command(self, prompt: str, model_id: str, context: Dict) -> str:
        """Generate command using local model via Ollama"""
        endpoint = self.config.get('LOCAL_MODEL_ENDPOINT', 'http://localhost:11434')
        
        payload = {
            "model": self.config.get('LOCAL_MODEL_NAME', 'llama2'),
            "prompt": self._build_local_prompt(prompt, context),
            "stream": False
        }
        
        response = requests.post(f"{endpoint}/api/generate", json=payload)
        
        if response.status_code == 200:
            return response.json().get('response', '').strip()
        else:
            raise Exception(f"Local model request failed: {response.status_code}")
    
    def _build_system_prompt(self, context: Dict = None) -> str:
        """Build system prompt for AI models"""
        base_prompt = """You are a helpful assistant that ONLY responds with valid shell commands. 
You can create scripts, manage files, and interact with the system. When the user input is vague 
or incomplete, respond with helpful shell commands that prompt for more details or provide useful 
scaffolding commands."""
        
        if context:
            if context.get('current_directory'):
                base_prompt += f"\n\nCurrent directory: {context['current_directory']}"
            
            if context.get('recent_commands'):
                base_prompt += f"\n\nRecent commands: {', '.join(context['recent_commands'][-3:])}"
            
            if context.get('os_info'):
                base_prompt += f"\n\nOperating System: {context['os_info']}"
        
        return base_prompt
    
    def _build_local_prompt(self, prompt: str, context: Dict = None) -> str:
        """Build prompt for local models"""
        full_prompt = f"Generate a shell command for: {prompt}\n\nCommand:"
        
        if context and context.get('current_directory'):
            full_prompt = f"Current directory: {context['current_directory']}\n{full_prompt}"
        
        return full_prompt
    
    def _get_provider_from_model(self, model_id: str) -> str:
        """Determine provider from model ID"""
        if model_id.startswith('gpt-'):
            return 'openai'
        elif model_id.startswith('claude-'):
            return 'anthropic'
        elif model_id in ['llama2', 'mistral', 'codellama']:
            return 'local'
        else:
            return 'openai'  # Default to OpenAI
    
    def _record_model_stats(self, model_id: str, success: bool, duration: float, 
                           input_tokens: int, output_tokens: int):
        """Record model performance statistics"""
        if model_id not in self.model_stats:
            self.model_stats[model_id] = {
                'total_requests': 0,
                'successful_requests': 0,
                'total_duration': 0.0,
                'total_input_tokens': 0,
                'total_output_tokens': 0,
                'avg_response_time': 0.0
            }
        
        stats = self.model_stats[model_id]
        stats['total_requests'] += 1
        
        if success:
            stats['successful_requests'] += 1
            stats['total_duration'] += duration
            stats['total_input_tokens'] += input_tokens
            stats['total_output_tokens'] += output_tokens
            stats['avg_response_time'] = stats['total_duration'] / stats['successful_requests']
    
    def get_model_stats(self) -> Dict:
        """Get comprehensive model performance statistics"""
        return self.model_stats
    
    def get_recommended_model(self, task_type: str = 'general') -> str:
        """Get recommended model based on task type"""
        recommendations = {
            'general': 'gpt-4o-mini',
            'complex': 'gpt-4o',
            'fast': 'gpt-3.5-turbo',
            'local': 'llama2',
            'analysis': 'claude-3-sonnet'
        }
        
        return recommendations.get(task_type, 'gpt-4o-mini')
