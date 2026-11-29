"""Carregado automaticamente pelo Python quando esta pasta está no PYTHONPATH (config.bat / config.sh).

Em algumas redes o IPv6 existe mas não alcança o Hugging Face nem o PyTorch: o Python tenta o
endereço IPv6 primeiro e fica parado até o tempo esgotar, e os downloads de modelos "falham do
nada". Aqui os endereços IPv4 passam para a frente da lista. Quem só tem IPv6 continua funcionando.

Para desligar: SOCIAL_SOUND_PREFER_IPV4=0.
"""
import os
import socket

if os.environ.get("SOCIAL_SOUND_PREFER_IPV4", "1") != "0" and not getattr(socket, "_social_sound_ipv4_first", False):
    _original_getaddrinfo = socket.getaddrinfo

    def _getaddrinfo_ipv4_first(*args, **kwargs):
        results = _original_getaddrinfo(*args, **kwargs)
        return sorted(results, key=lambda item: 0 if item[0] == socket.AF_INET else 1)

    socket.getaddrinfo = _getaddrinfo_ipv4_first
    socket._social_sound_ipv4_first = True
