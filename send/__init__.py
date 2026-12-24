"""Envío de mensajes mediante el patrón Bridge."""
from .send_abstraction import SendAbstraction
from .send_abstraction_impl import SendAbstractionImpl
from .send_implementor import SendImplementor

__all__ = ["SendAbstraction", "SendAbstractionImpl", "SendImplementor"]
