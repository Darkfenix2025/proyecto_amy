#!/usr/bin/env python3
"""
Script to check if the backend is running and accessible.
"""

import requests
import time
import sys


def check_backend(max_attempts=10, delay=2):
    """Check if backend is accessible."""
    print(f"🔍 Verificando conexión al backend...")
    
    for i in range(max_attempts):
        try:
            response = requests.get('http://localhost:8000/docs', timeout=5)
            if response.status_code == 200:
                print('✅ Backend conectado correctamente')
                return True
        except Exception as e:
            pass
        
        if i < max_attempts - 1:  # Don't print on last attempt
            print(f'⏳ Intento {i+1}/{max_attempts}...')
            time.sleep(delay)
    
    print('❌ No se pudo conectar al backend')
    return False


if __name__ == "__main__":
    success = check_backend()
    sys.exit(0 if success else 1)