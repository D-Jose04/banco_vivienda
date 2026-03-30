from django.db import models

class Roles(models.Model):
    id_rol = models.AutoField(primary_key=True)
    nombre_rol = models.CharField(unique=True, max_length=50)

    class Meta:
        managed = False
        db_table = 'roles'
    
    def __str__(self):
        return self.nombre_rol

class Usuarios(models.Model):
    id_usuario = models.AutoField(primary_key=True)
    id_rol = models.ForeignKey(Roles, models.DO_NOTHING, db_column='id_rol')
    username = models.CharField(unique=True, max_length=50)
    password_hash = models.CharField(max_length=255)
    estado = models.BooleanField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'usuarios'
        
    def __str__(self):
        return self.username

class Clientes(models.Model):
    id_cliente = models.AutoField(primary_key=True)
    id_usuario = models.OneToOneField('Usuarios', models.DO_NOTHING, db_column='id_usuario')
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    dpi = models.CharField(unique=True, max_length=20)
    direccion = models.TextField(blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'clientes'
        
    def __str__(self):
        return f"{self.nombres} {self.apellidos}"

class Cuentas(models.Model):
    id_cuenta = models.AutoField(primary_key=True)
    id_cliente = models.ForeignKey(Clientes, models.DO_NOTHING, db_column='id_cliente')
    numero_cuenta = models.CharField(unique=True, max_length=20)
    tipo_cuenta = models.CharField(max_length=50)
    saldo = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    fecha_apertura = models.DateField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'cuentas'
        
    def __str__(self):
        return self.numero_cuenta

class Prestamos(models.Model):
    id_prestamo = models.AutoField(primary_key=True)
    id_cliente = models.ForeignKey(Clientes, models.DO_NOTHING, db_column='id_cliente')
    monto_total = models.DecimalField(max_digits=15, decimal_places=2)
    saldo_pendiente = models.DecimalField(max_digits=15, decimal_places=2)
    tasa_interes = models.DecimalField(max_digits=5, decimal_places=2)
    fecha_solicitud = models.DateField(blank=True, null=True)
    estado = models.CharField(max_length=20, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'prestamos'
        
    def __str__(self):
        return f"Préstamo #{self.id_prestamo}"

class Pagos(models.Model):
    id_pago = models.AutoField(primary_key=True)
    id_prestamo = models.ForeignKey('Prestamos', models.DO_NOTHING, db_column='id_prestamo')
    monto_pagado = models.DecimalField(max_digits=15, decimal_places=2)
    fecha_pago = models.DateField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'pagos'