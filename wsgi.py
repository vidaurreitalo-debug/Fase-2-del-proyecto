# Puente para el servidor (guia 13): uWSGI busca una variable llamada
# "application". Nuestra app se llama "app", asi que solo se renombra.
from app import app as application
