from django.contrib import admin
from .models import Roles, Usuarios, Clientes, Cuentas, Prestamos, Pagos

# Registramos nuestros modelos para verlos en el panel web
admin.site.register(Roles)
admin.site.register(Usuarios)
admin.site.register(Clientes)
admin.site.register(Cuentas)
admin.site.register(Prestamos)
admin.site.register(Pagos)