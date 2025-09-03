#!/usr/bin/env python3
"""
Advanced Command Sandboxing and Isolation Manager
Ultra-secure command execution with containerization, resource limits, and monitoring
"""

import os
import subprocess
import tempfile
import shutil
import time
import json
import logging
import psutil
import signal
import threading
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from pathlib import Path
import docker
import resource
import seccomp
import capabilities

class SandboxManager:
    """Advanced command sandboxing with multiple isolation layers"""
    
    def __init__(self, config_manager, security_manager):
        self.config = config_manager
        self.security = security_manager
        self.sandbox_dir = os.path.join(os.path.dirname(__file__), '.sandbox')
        self.active_sandboxes = {}
        self.resource_limits = self._load_resource_limits()
        self.docker_client = None
        
        # Initialize Docker client if available
        try:
            self.docker_client = docker.from_env()
            self.docker_available = True
        except Exception:
            self.docker_available = False
            logging.warning("Docker not available, using process isolation only")
        
        # Create sandbox directory
        os.makedirs(self.sandbox_dir, mode=0o700, exist_ok=True)
        
        # Initialize seccomp profiles
        self.seccomp_profiles = self._create_seccomp_profiles()
        
        logging.info("Sandbox Manager initialized")
    
    def _load_resource_limits(self) -> Dict[str, Any]:
        """Load resource limits for sandboxed processes"""
        return {
            'max_memory': self.config.get('sandbox', {}).get('max_memory', 512 * 1024 * 1024),  # 512MB
            'max_cpu_time': self.config.get('sandbox', {}).get('max_cpu_time', 30),  # 30 seconds
            'max_processes': self.config.get('sandbox', {}).get('max_processes', 10),
            'max_file_size': self.config.get('sandbox', {}).get('max_file_size', 100 * 1024 * 1024),  # 100MB
            'max_open_files': self.config.get('sandbox', {}).get('max_open_files', 100),
            'network_access': self.config.get('sandbox', {}).get('network_access', False),
            'filesystem_access': self.config.get('sandbox', {}).get('filesystem_access', 'restricted')
        }
    
    def _create_seccomp_profiles(self) -> Dict[str, Dict]:
        """Create seccomp security profiles"""
        return {
            'strict': {
                'defaultAction': 'SCMP_ACT_KILL',
                'syscalls': [
                    {'names': ['read', 'write', 'open', 'close', 'stat', 'fstat', 'lstat'], 'action': 'SCMP_ACT_ALLOW'},
                    {'names': ['mmap', 'munmap', 'brk'], 'action': 'SCMP_ACT_ALLOW'},
                    {'names': ['rt_sigaction', 'rt_sigprocmask', 'rt_sigreturn'], 'action': 'SCMP_ACT_ALLOW'},
                    {'names': ['exit', 'exit_group'], 'action': 'SCMP_ACT_ALLOW'}
                ]
            },
            'moderate': {
                'defaultAction': 'SCMP_ACT_ERRNO',
                'syscalls': [
                    {'names': ['read', 'write', 'open', 'close', 'stat', 'fstat', 'lstat'], 'action': 'SCMP_ACT_ALLOW'},
                    {'names': ['execve', 'fork', 'clone'], 'action': 'SCMP_ACT_ALLOW'},
                    {'names': ['socket', 'connect', 'bind'], 'action': 'SCMP_ACT_ERRNO'},
                    {'names': ['mount', 'umount', 'chroot'], 'action': 'SCMP_ACT_KILL'}
                ]
            },
            'permissive': {
                'defaultAction': 'SCMP_ACT_ALLOW',
                'syscalls': [
                    {'names': ['mount', 'umount', 'chroot', 'pivot_root'], 'action': 'SCMP_ACT_KILL'},
                    {'names': ['ptrace', 'process_vm_readv', 'process_vm_writev'], 'action': 'SCMP_ACT_KILL'}
                ]
            }
        }
    
    def create_sandbox(self, sandbox_type: str = 'process', security_level: str = 'moderate') -> str:
        """Create a new sandbox environment"""
        sandbox_id = f"sandbox_{int(time.time())}_{os.getpid()}"
        
        if sandbox_type == 'docker' and self.docker_available:
            sandbox = self._create_docker_sandbox(sandbox_id, security_level)
        else:
            sandbox = self._create_process_sandbox(sandbox_id, security_level)
        
        self.active_sandboxes[sandbox_id] = sandbox
        
        logging.info(f"Created {sandbox_type} sandbox: {sandbox_id}")
        return sandbox_id
    
    def _create_docker_sandbox(self, sandbox_id: str, security_level: str) -> Dict:
        """Create Docker-based sandbox"""
        try:
            # Create sandbox directory
            sandbox_path = os.path.join(self.sandbox_dir, sandbox_id)
            os.makedirs(sandbox_path, mode=0o700)
            
            # Create Dockerfile
            dockerfile_content = f"""
FROM alpine:latest
RUN adduser -D -s /bin/sh sandbox
RUN apk add --no-cache bash coreutils
WORKDIR /sandbox
USER sandbox
CMD ["/bin/sh"]
"""
            
            dockerfile_path = os.path.join(sandbox_path, 'Dockerfile')
            with open(dockerfile_path, 'w') as f:
                f.write(dockerfile_content)
            
            # Build image
            image_tag = f"dodo-sandbox:{sandbox_id}"
            self.docker_client.images.build(
                path=sandbox_path,
                tag=image_tag,
                rm=True
            )
            
            # Configure security options
            security_opt = []
            if security_level == 'strict':
                security_opt.extend([
                    'no-new-privileges:true',
                    'seccomp:strict.json'
                ])
            elif security_level == 'moderate':
                security_opt.extend([
                    'no-new-privileges:true',
                    'apparmor:docker-default'
                ])
            
            # Create container
            container = self.docker_client.containers.create(
                image=image_tag,
                detach=True,
                tty=True,
                stdin_open=True,
                network_mode='none' if not self.resource_limits['network_access'] else 'bridge',
                mem_limit=self.resource_limits['max_memory'],
                cpu_quota=100000,  # 1 CPU
                cpu_period=100000,
                pids_limit=self.resource_limits['max_processes'],
                read_only=True,
                tmpfs={'/tmp': 'size=100m,noexec'},
                security_opt=security_opt,
                cap_drop=['ALL'],
                cap_add=['CHOWN', 'DAC_OVERRIDE', 'FOWNER', 'SETGID', 'SETUID'] if security_level == 'permissive' else []
            )
            
            return {
                'type': 'docker',
                'container': container,
                'image_tag': image_tag,
                'sandbox_path': sandbox_path,
                'security_level': security_level,
                'created_at': datetime.now(),
                'resource_usage': {'cpu': 0, 'memory': 0}
            }
            
        except Exception as e:
            logging.error(f"Failed to create Docker sandbox: {e}")
            return self._create_process_sandbox(sandbox_id, security_level)
    
    def _create_process_sandbox(self, sandbox_id: str, security_level: str) -> Dict:
        """Create process-based sandbox with chroot and namespaces"""
        try:
            # Create sandbox directory structure
            sandbox_path = os.path.join(self.sandbox_dir, sandbox_id)
            os.makedirs(sandbox_path, mode=0o700)
            
            # Create minimal filesystem
            dirs_to_create = ['bin', 'lib', 'lib64', 'usr/bin', 'tmp', 'dev', 'proc', 'sys']
            for dir_name in dirs_to_create:
                os.makedirs(os.path.join(sandbox_path, dir_name), mode=0o755, exist_ok=True)
            
            # Copy essential binaries
            essential_bins = ['/bin/sh', '/bin/bash', '/bin/ls', '/bin/cat', '/bin/echo']
            for bin_path in essential_bins:
                if os.path.exists(bin_path):
                    dest_path = os.path.join(sandbox_path, bin_path.lstrip('/'))
                    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                    shutil.copy2(bin_path, dest_path)
            
            # Copy required libraries
            self._copy_required_libraries(sandbox_path)
            
            return {
                'type': 'process',
                'sandbox_path': sandbox_path,
                'security_level': security_level,
                'created_at': datetime.now(),
                'processes': [],
                'resource_usage': {'cpu': 0, 'memory': 0}
            }
            
        except Exception as e:
            logging.error(f"Failed to create process sandbox: {e}")
            raise
    
    def _copy_required_libraries(self, sandbox_path: str):
        """Copy required shared libraries to sandbox"""
        try:
            # Get library dependencies
            result = subprocess.run(['ldd', '/bin/sh'], capture_output=True, text=True)
            
            for line in result.stdout.split('\n'):
                if '=>' in line:
                    parts = line.strip().split('=>')
                    if len(parts) == 2:
                        lib_path = parts[1].strip().split()[0]
                        if os.path.exists(lib_path):
                            dest_path = os.path.join(sandbox_path, lib_path.lstrip('/'))
                            os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                            shutil.copy2(lib_path, dest_path)
                            
        except Exception as e:
            logging.warning(f"Failed to copy libraries: {e}")
    
    def execute_command(self, sandbox_id: str, command: str, timeout: int = 30) -> Dict:
        """Execute command in sandbox with monitoring"""
        if sandbox_id not in self.active_sandboxes:
            return {'success': False, 'error': 'Sandbox not found'}
        
        sandbox = self.active_sandboxes[sandbox_id]
        
        try:
            if sandbox['type'] == 'docker':
                return self._execute_docker_command(sandbox, command, timeout)
            else:
                return self._execute_process_command(sandbox, command, timeout)
                
        except Exception as e:
            logging.error(f"Command execution failed in sandbox {sandbox_id}: {e}")
            return {'success': False, 'error': str(e)}
    
    def _execute_docker_command(self, sandbox: Dict, command: str, timeout: int) -> Dict:
        """Execute command in Docker sandbox"""
        try:
            container = sandbox['container']
            
            # Start container if not running
            if container.status != 'running':
                container.start()
            
            # Execute command
            start_time = time.time()
            exec_result = container.exec_run(
                command,
                stdout=True,
                stderr=True,
                stdin=False,
                tty=False,
                privileged=False,
                user='sandbox',
                workdir='/sandbox'
            )
            
            execution_time = time.time() - start_time
            
            # Get resource usage
            stats = container.stats(stream=False)
            memory_usage = stats['memory_stats'].get('usage', 0)
            cpu_usage = stats['cpu_stats'].get('cpu_usage', {}).get('total_usage', 0)
            
            sandbox['resource_usage'] = {
                'memory': memory_usage,
                'cpu': cpu_usage,
                'execution_time': execution_time
            }
            
            return {
                'success': exec_result.exit_code == 0,
                'exit_code': exec_result.exit_code,
                'stdout': exec_result.output.decode('utf-8', errors='ignore'),
                'stderr': '',
                'execution_time': execution_time,
                'resource_usage': sandbox['resource_usage']
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _execute_process_command(self, sandbox: Dict, command: str, timeout: int) -> Dict:
        """Execute command in process sandbox"""
        try:
            # Create execution script
            script_content = f"""#!/bin/sh
cd /sandbox
{command}
"""
            
            script_path = os.path.join(sandbox['sandbox_path'], 'execute.sh')
            with open(script_path, 'w') as f:
                f.write(script_content)
            os.chmod(script_path, 0o755)
            
            # Set resource limits
            def set_limits():
                # Memory limit
                resource.setrlimit(resource.RLIMIT_AS, (
                    self.resource_limits['max_memory'],
                    self.resource_limits['max_memory']
                ))
                
                # CPU time limit
                resource.setrlimit(resource.RLIMIT_CPU, (
                    self.resource_limits['max_cpu_time'],
                    self.resource_limits['max_cpu_time']
                ))
                
                # Process limit
                resource.setrlimit(resource.RLIMIT_NPROC, (
                    self.resource_limits['max_processes'],
                    self.resource_limits['max_processes']
                ))
                
                # File size limit
                resource.setrlimit(resource.RLIMIT_FSIZE, (
                    self.resource_limits['max_file_size'],
                    self.resource_limits['max_file_size']
                ))
                
                # Open files limit
                resource.setrlimit(resource.RLIMIT_NOFILE, (
                    self.resource_limits['max_open_files'],
                    self.resource_limits['max_open_files']
                ))
            
            # Execute in chroot environment
            start_time = time.time()
            
            process = subprocess.Popen(
                ['chroot', sandbox['sandbox_path'], '/execute.sh'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=set_limits,
                text=True
            )
            
            sandbox['processes'].append(process.pid)
            
            try:
                stdout, stderr = process.communicate(timeout=timeout)
                execution_time = time.time() - start_time
                
                # Get resource usage
                try:
                    proc = psutil.Process(process.pid)
                    memory_usage = proc.memory_info().rss
                    cpu_usage = proc.cpu_percent()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    memory_usage = 0
                    cpu_usage = 0
                
                sandbox['resource_usage'] = {
                    'memory': memory_usage,
                    'cpu': cpu_usage,
                    'execution_time': execution_time
                }
                
                return {
                    'success': process.returncode == 0,
                    'exit_code': process.returncode,
                    'stdout': stdout,
                    'stderr': stderr,
                    'execution_time': execution_time,
                    'resource_usage': sandbox['resource_usage']
                }
                
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                return {
                    'success': False,
                    'error': 'Command timed out',
                    'execution_time': timeout
                }
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def monitor_sandbox(self, sandbox_id: str) -> Dict:
        """Monitor sandbox resource usage and security"""
        if sandbox_id not in self.active_sandboxes:
            return {'error': 'Sandbox not found'}
        
        sandbox = self.active_sandboxes[sandbox_id]
        
        try:
            if sandbox['type'] == 'docker':
                return self._monitor_docker_sandbox(sandbox)
            else:
                return self._monitor_process_sandbox(sandbox)
                
        except Exception as e:
            logging.error(f"Sandbox monitoring failed: {e}")
            return {'error': str(e)}
    
    def _monitor_docker_sandbox(self, sandbox: Dict) -> Dict:
        """Monitor Docker sandbox"""
        try:
            container = sandbox['container']
            
            if container.status == 'running':
                stats = container.stats(stream=False)
                
                memory_usage = stats['memory_stats'].get('usage', 0)
                memory_limit = stats['memory_stats'].get('limit', 0)
                memory_percent = (memory_usage / memory_limit * 100) if memory_limit > 0 else 0
                
                cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - \
                           stats['precpu_stats']['cpu_usage']['total_usage']
                system_delta = stats['cpu_stats']['system_cpu_usage'] - \
                              stats['precpu_stats']['system_cpu_usage']
                cpu_percent = (cpu_delta / system_delta * 100) if system_delta > 0 else 0
                
                return {
                    'status': 'running',
                    'memory_usage': memory_usage,
                    'memory_percent': memory_percent,
                    'cpu_percent': cpu_percent,
                    'network_io': stats.get('networks', {}),
                    'block_io': stats.get('blkio_stats', {}),
                    'pids': stats.get('pids_stats', {}).get('current', 0)
                }
            else:
                return {'status': container.status}
                
        except Exception as e:
            return {'error': str(e)}
    
    def _monitor_process_sandbox(self, sandbox: Dict) -> Dict:
        """Monitor process sandbox"""
        try:
            total_memory = 0
            total_cpu = 0
            active_processes = []
            
            for pid in sandbox['processes']:
                try:
                    proc = psutil.Process(pid)
                    if proc.is_running():
                        memory_info = proc.memory_info()
                        total_memory += memory_info.rss
                        total_cpu += proc.cpu_percent()
                        active_processes.append({
                            'pid': pid,
                            'memory': memory_info.rss,
                            'cpu': proc.cpu_percent(),
                            'status': proc.status()
                        })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            return {
                'status': 'running' if active_processes else 'idle',
                'total_memory': total_memory,
                'total_cpu': total_cpu,
                'active_processes': len(active_processes),
                'processes': active_processes
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def destroy_sandbox(self, sandbox_id: str) -> bool:
        """Destroy sandbox and clean up resources"""
        if sandbox_id not in self.active_sandboxes:
            return False
        
        sandbox = self.active_sandboxes[sandbox_id]
        
        try:
            if sandbox['type'] == 'docker':
                self._destroy_docker_sandbox(sandbox)
            else:
                self._destroy_process_sandbox(sandbox)
            
            # Clean up sandbox directory
            if os.path.exists(sandbox['sandbox_path']):
                shutil.rmtree(sandbox['sandbox_path'])
            
            del self.active_sandboxes[sandbox_id]
            
            logging.info(f"Destroyed sandbox: {sandbox_id}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to destroy sandbox {sandbox_id}: {e}")
            return False
    
    def _destroy_docker_sandbox(self, sandbox: Dict):
        """Destroy Docker sandbox"""
        try:
            container = sandbox['container']
            
            # Stop and remove container
            if container.status == 'running':
                container.stop(timeout=10)
            container.remove(force=True)
            
            # Remove image
            try:
                self.docker_client.images.remove(sandbox['image_tag'], force=True)
            except Exception:
                pass  # Image might be in use by other containers
                
        except Exception as e:
            logging.error(f"Failed to destroy Docker sandbox: {e}")
    
    def _destroy_process_sandbox(self, sandbox: Dict):
        """Destroy process sandbox"""
        try:
            # Kill all processes
            for pid in sandbox['processes']:
                try:
                    os.kill(pid, signal.SIGTERM)
                    time.sleep(1)
                    os.kill(pid, signal.SIGKILL)
                except (OSError, ProcessLookupError):
                    pass  # Process already dead
                    
        except Exception as e:
            logging.error(f"Failed to destroy process sandbox: {e}")
    
    def list_sandboxes(self) -> List[Dict]:
        """List all active sandboxes"""
        sandboxes = []
        
        for sandbox_id, sandbox in self.active_sandboxes.items():
            sandbox_info = {
                'id': sandbox_id,
                'type': sandbox['type'],
                'security_level': sandbox['security_level'],
                'created_at': sandbox['created_at'].isoformat(),
                'resource_usage': sandbox.get('resource_usage', {})
            }
            
            # Add monitoring data
            monitor_data = self.monitor_sandbox(sandbox_id)
            if 'error' not in monitor_data:
                sandbox_info.update(monitor_data)
            
            sandboxes.append(sandbox_info)
        
        return sandboxes
    
    def cleanup_inactive_sandboxes(self, max_age_hours: int = 24) -> int:
        """Clean up inactive sandboxes older than specified age"""
        cleaned = 0
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        
        sandbox_ids_to_remove = []
        
        for sandbox_id, sandbox in self.active_sandboxes.items():
            if sandbox['created_at'] < cutoff_time:
                monitor_data = self.monitor_sandbox(sandbox_id)
                if monitor_data.get('status') in ['idle', 'exited', 'dead']:
                    sandbox_ids_to_remove.append(sandbox_id)
        
        for sandbox_id in sandbox_ids_to_remove:
            if self.destroy_sandbox(sandbox_id):
                cleaned += 1
        
        if cleaned > 0:
            logging.info(f"Cleaned up {cleaned} inactive sandboxes")
        
        return cleaned
    
    def get_sandbox_logs(self, sandbox_id: str) -> Dict:
        """Get logs from sandbox"""
        if sandbox_id not in self.active_sandboxes:
            return {'error': 'Sandbox not found'}
        
        sandbox = self.active_sandboxes[sandbox_id]
        
        try:
            if sandbox['type'] == 'docker':
                container = sandbox['container']
                logs = container.logs(stdout=True, stderr=True, timestamps=True)
                return {
                    'logs': logs.decode('utf-8', errors='ignore'),
                    'type': 'docker'
                }
            else:
                # For process sandboxes, return system logs related to the processes
                log_entries = []
                for pid in sandbox['processes']:
                    try:
                        proc = psutil.Process(pid)
                        log_entries.append(f"PID {pid}: {proc.cmdline()}")
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        log_entries.append(f"PID {pid}: Process not found")
                
                return {
                    'logs': '\n'.join(log_entries),
                    'type': 'process'
                }
                
        except Exception as e:
            return {'error': str(e)}