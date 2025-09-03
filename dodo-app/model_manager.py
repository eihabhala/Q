import openai
import requests
import json
import logging
from typing import Dict, List, Optional, Tuple
from openai import OpenAI
from datetime import datetime

# Import AI model clients
try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

try:
    import google.generativeai as genai
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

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
        
        # Anthropic (Claude)
        anthropic_key = self.config.get('ANTHROPIC_API_KEY')
        if anthropic_key and ANTHROPIC_AVAILABLE:
            self.clients['anthropic'] = anthropic.Anthropic(api_key=anthropic_key)
        
        # Google (Gemini)
        google_key = self.config.get('GOOGLE_API_KEY')
        if google_key and GOOGLE_AVAILABLE:
            genai.configure(api_key=google_key)
            self.clients['google'] = genai
        
        # Ollama (Local models)
        if OLLAMA_AVAILABLE:
            try:
                # Test connection to Ollama
                ollama_client = ollama.Client(
                    host=self.config.get('LOCAL_MODEL_ENDPOINT', 'http://localhost:11434')
                )
                # Test if Ollama is running
                ollama_client.list()
                self.clients['ollama'] = ollama_client
            except Exception as e:
                logging.warning(f"Ollama not available: {e}")
        
        # Hugging Face (for additional models)
        hf_token = self.config.get('HUGGINGFACE_API_KEY')
        if hf_token:
            self.clients['huggingface'] = {
                'api_key': hf_token,
                'endpoint': 'https://api-inference.huggingface.co/models/'
            }
    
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
                    'id': 'claude-3-5-sonnet-20241022',
                    'name': 'Claude 3.5 Sonnet',
                    'description': 'Most advanced Claude model with superior reasoning',
                    'context_length': 200000,
                    'cost_per_1k_tokens': 0.003,
                    'capabilities': ['text', 'code', 'reasoning', 'analysis', 'vision']
                },
                {
                    'id': 'claude-3-haiku-20240307',
                    'name': 'Claude 3 Haiku',
                    'description': 'Fast and lightweight Claude model',
                    'context_length': 200000,
                    'cost_per_1k_tokens': 0.00025,
                    'capabilities': ['text', 'code', 'reasoning']
                },
                {
                    'id': 'claude-3-sonnet-20240229',
                    'name': 'Claude 3 Sonnet',
                    'description': 'Balanced performance and capability',
                    'context_length': 200000,
                    'cost_per_1k_tokens': 0.003,
                    'capabilities': ['text', 'code', 'reasoning', 'analysis']
                },
                {
                    'id': 'claude-3-opus-20240229',
                    'name': 'Claude 3 Opus',
                    'description': 'Most powerful Claude model for complex tasks',
                    'context_length': 200000,
                    'cost_per_1k_tokens': 0.015,
                    'capabilities': ['text', 'code', 'reasoning', 'analysis', 'creative']
                }
            ],
            'google': [
                {
                    'id': 'gemini-1.5-pro',
                    'name': 'Gemini 1.5 Pro',
                    'description': 'Advanced Google model with large context window',
                    'context_length': 2000000,
                    'cost_per_1k_tokens': 0.0035,
                    'capabilities': ['text', 'code', 'reasoning', 'vision', 'multimodal']
                },
                {
                    'id': 'gemini-1.5-flash',
                    'name': 'Gemini 1.5 Flash',
                    'description': 'Fast and efficient Gemini model',
                    'context_length': 1000000,
                    'cost_per_1k_tokens': 0.00075,
                    'capabilities': ['text', 'code', 'reasoning', 'vision']
                },
                {
                    'id': 'gemini-pro',
                    'name': 'Gemini Pro',
                    'description': 'Standard Gemini model for general tasks',
                    'context_length': 32000,
                    'cost_per_1k_tokens': 0.0005,
                    'capabilities': ['text', 'code', 'reasoning']
                }
            ],
            'ollama': [
                {
                    'id': 'llama3.2',
                    'name': 'Llama 3.2',
                    'description': 'Latest Llama model with improved capabilities',
                    'context_length': 128000,
                    'cost_per_1k_tokens': 0.0,
                    'capabilities': ['text', 'code', 'reasoning']
                },
                {
                    'id': 'llama3.1',
                    'name': 'Llama 3.1',
                    'description': 'Advanced Llama model with large context',
                    'context_length': 128000,
                    'cost_per_1k_tokens': 0.0,
                    'capabilities': ['text', 'code', 'reasoning']
                },
                {
                    'id': 'codellama',
                    'name': 'Code Llama',
                    'description': 'Specialized for code generation and analysis',
                    'context_length': 16000,
                    'cost_per_1k_tokens': 0.0,
                    'capabilities': ['code', 'programming', 'debugging']
                },
                {
                    'id': 'mistral',
                    'name': 'Mistral 7B',
                    'description': 'Efficient open-source model',
                    'context_length': 32000,
                    'cost_per_1k_tokens': 0.0,
                    'capabilities': ['text', 'code', 'reasoning']
                },
                {
                    'id': 'phi3',
                    'name': 'Phi-3',
                    'description': 'Microsoft\'s small but capable model',
                    'context_length': 128000,
                    'cost_per_1k_tokens': 0.0,
                    'capabilities': ['text', 'code', 'reasoning']
                },
                {
                    'id': 'qwen2.5',
                    'name': 'Qwen 2.5',
                    'description': 'Alibaba\'s multilingual model',
                    'context_length': 32000,
                    'cost_per_1k_tokens': 0.0,
                    'capabilities': ['text', 'code', 'multilingual']
                }
            ],
            'huggingface': [
                {
                    'id': 'microsoft/DialoGPT-medium',
                    'name': 'DialoGPT Medium',
                    'description': 'Conversational AI model',
                    'context_length': 1024,
                    'cost_per_1k_tokens': 0.0,
                    'capabilities': ['text', 'conversation']
                },
                {
                    'id': 'bigcode/starcoder2-15b',
                    'name': 'StarCoder2 15B',
                    'description': 'Advanced code generation model',
                    'context_length': 16000,
                    'cost_per_1k_tokens': 0.0,
                    'capabilities': ['code', 'programming']
                }
            ]
        }
        
        # Filter by available clients
        available_models = {}
        for provider, provider_models in models.items():
            if provider in self.clients:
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
            elif provider == 'google':
                command = self._generate_google_command(prompt, model_id, context)
            elif provider == 'ollama':
                command = self._generate_ollama_command(prompt, model_id, context)
            elif provider == 'huggingface':
                command = self._generate_huggingface_command(prompt, model_id, context)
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
        """Generate command using Anthropic Claude"""
        client = self.clients.get('anthropic')
        if not client:
            raise ValueError("Anthropic client not available")
        
        system_prompt = self._build_system_prompt(context)
        
        response = client.messages.create(
            model=model_id,
            max_tokens=500,
            temperature=0.1,
            system=system_prompt,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        return response.content[0].text.strip()
    
    def _generate_google_command(self, prompt: str, model_id: str, context: Dict) -> str:
        """Generate command using Google Gemini"""
        client = self.clients.get('google')
        if not client:
            raise ValueError("Google client not available")
        
        model = client.GenerativeModel(model_id)
        system_prompt = self._build_system_prompt(context)
        full_prompt = f"{system_prompt}\n\nUser request: {prompt}"
        
        response = model.generate_content(
            full_prompt,
            generation_config=client.types.GenerationConfig(
                temperature=0.1,
                max_output_tokens=500,
            )
        )
        
        return response.text.strip()
    
    def _generate_ollama_command(self, prompt: str, model_id: str, context: Dict) -> str:
        """Generate command using Ollama local models"""
        client = self.clients.get('ollama')
        if not client:
            raise ValueError("Ollama client not available")
        
        system_prompt = self._build_system_prompt(context)
        
        response = client.chat(
            model=model_id,
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': prompt}
            ],
            options={
                'temperature': 0.1,
                'num_predict': 500
            }
        )
        
        return response['message']['content'].strip()
    
    def _generate_huggingface_command(self, prompt: str, model_id: str, context: Dict) -> str:
        """Generate command using Hugging Face models"""
        hf_config = self.clients.get('huggingface')
        if not hf_config:
            raise ValueError("Hugging Face client not available")
        
        headers = {"Authorization": f"Bearer {hf_config['api_key']}"}
        endpoint = f"{hf_config['endpoint']}{model_id}"
        
        system_prompt = self._build_system_prompt(context)
        full_prompt = f"{system_prompt}\n\nUser: {prompt}\nAssistant:"
        
        payload = {
            "inputs": full_prompt,
            "parameters": {
                "max_new_tokens": 500,
                "temperature": 0.1,
                "return_full_text": False
            }
        }
        
        response = requests.post(endpoint, headers=headers, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            if isinstance(result, list) and len(result) > 0:
                return result[0].get('generated_text', '').strip()
            return str(result).strip()
        else:
            raise Exception(f"Hugging Face request failed: {response.status_code}")
    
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
        elif model_id.startswith('gemini'):
            return 'google'
        elif model_id in ['llama3.2', 'llama3.1', 'llama2', 'mistral', 'codellama', 'phi3', 'qwen2.5']:
            return 'ollama'
        elif '/' in model_id:  # Hugging Face model format
            return 'huggingface'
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
            'complex': 'claude-3-5-sonnet-20241022',
            'fast': 'gemini-1.5-flash',
            'local': 'llama3.2',
            'analysis': 'claude-3-opus-20240229',
            'code': 'codellama',
            'multimodal': 'gemini-1.5-pro',
            'creative': 'claude-3-opus-20240229',
            'cost_effective': 'gpt-3.5-turbo',
            'large_context': 'gemini-1.5-pro'
        }
        
        return recommendations.get(task_type, 'gpt-4o-mini')
    
    def get_available_local_models(self) -> List[str]:
        """Get list of available local models from Ollama"""
        if 'ollama' not in self.clients:
            return []
        
        try:
            models = self.clients['ollama'].list()
            return [model['name'] for model in models.get('models', [])]
        except Exception as e:
            logging.warning(f"Failed to get local models: {e}")
            return []
    
    def pull_local_model(self, model_name: str) -> bool:
        """Pull a model to Ollama"""
        if 'ollama' not in self.clients:
            return False
        
        try:
            self.clients['ollama'].pull(model_name)
            return True
        except Exception as e:
            logging.error(f"Failed to pull model {model_name}: {e}")
            return False
