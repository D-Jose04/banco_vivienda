from django.shortcuts import render, redirect
from django.contrib import messages
from .models import Usuarios, Clientes, Cuentas, Prestamos, Pagos
from datetime import date
from decimal import Decimal

# 1. LA VISTA DEL LOGIN
def login_view(request):
    if request.method == 'POST':
        user_ingresado = request.POST.get('username')
        pass_ingresado = request.POST.get('password')
        
        try:
            usuario = Usuarios.objects.get(username=user_ingresado, password_hash=pass_ingresado)
            
            request.session['usuario_id'] = usuario.id_usuario
            request.session['rol_nombre'] = usuario.id_rol.nombre_rol
            
            if usuario.id_rol.nombre_rol == 'Cliente':
                return redirect('vista_cliente') 
            else:
                return redirect('vista_colaborador') 
                
        except Usuarios.DoesNotExist:
            messages.error(request, 'Usuario o contraseña incorrectos.')

    return render(request, 'login.html')


# 2. LA VISTA DEL PANEL DEL CLIENTE
def vista_cliente(request):
    if 'usuario_id' not in request.session:
        return redirect('login')
    
    usuario_id = request.session['usuario_id']
    
    try:
        cliente_actual = Clientes.objects.get(id_usuario=usuario_id)
        mis_cuentas = Cuentas.objects.filter(id_cliente=cliente_actual.id_cliente)
        mis_prestamos = Prestamos.objects.filter(id_cliente=cliente_actual.id_cliente)
        
        contexto = {
            'cliente': cliente_actual,
            'cuentas': mis_cuentas,
            'prestamos': mis_prestamos
        }
        return render(request, 'cliente.html', contexto)
        
    except Clientes.DoesNotExist:
        return render(request, 'cliente.html', {'error': 'No se encontraron los datos del cliente.'})


# 3. LA VISTA PARA SOLICITAR CRÉDITO
def solicitar_credito(request):
    if 'usuario_id' not in request.session:
        return redirect('login')
    
    usuario_id = request.session['usuario_id']
    cliente_actual = Clientes.objects.get(id_usuario=usuario_id)

    if request.method == 'POST':
        monto_solicitado = request.POST.get('monto')
        
        nuevo_prestamo = Prestamos(
            id_cliente=cliente_actual,
            monto_total=monto_solicitado,
            saldo_pendiente=monto_solicitado,
            tasa_interes=12.50, 
            fecha_solicitud=date.today(),
            estado='Pendiente' 
        )
        nuevo_prestamo.save()
        
        messages.success(request, f'¡Tu solicitud de crédito por Q {monto_solicitado} ha sido enviada a revisión!')
        return redirect('vista_cliente')

    return render(request, 'solicitar_credito.html', {'cliente': cliente_actual})


# 4. LA VISTA DEL PANEL DEL COLABORADOR (FUSIONADA: Buscador + Préstamos)
def vista_colaborador(request):
    # Seguridad: Solo entran colaboradores
    if 'usuario_id' not in request.session or request.session.get('rol_nombre') != 'Colaborador':
        return redirect('login')
    
    contexto = {}

    # Lógica del buscador por DPI
    if request.method == 'GET' and 'buscar_dpi' in request.GET:
        dpi_buscado = request.GET.get('buscar_dpi')
        try:
            cliente_encontrado = Clientes.objects.get(dpi=dpi_buscado)
            contexto['cliente_buscado'] = cliente_encontrado
            contexto['cuentas'] = Cuentas.objects.filter(id_cliente=cliente_encontrado.id_cliente)
            contexto['prestamos'] = Prestamos.objects.filter(id_cliente=cliente_encontrado.id_cliente)
        except Clientes.DoesNotExist:
            contexto['error'] = 'No se encontró ningún cliente con ese DPI. Verifique el número.'

    # Lógica de préstamos pendientes y lista de clientes
    contexto['prestamos_pendientes'] = Prestamos.objects.filter(estado='Pendiente')
    contexto['clientes_totales'] = Clientes.objects.all()

    return render(request, 'colaborador.html', contexto)


# 5. LA FUNCIÓN PARA ACEPTAR O RECHAZAR EL PRÉSTAMO
def gestionar_prestamo(request, prestamo_id, accion):
    if 'usuario_id' not in request.session or request.session.get('rol_nombre') != 'Colaborador':
        return redirect('login')
        
    try:
        prestamo = Prestamos.objects.get(id_prestamo=prestamo_id)
        
        if accion == 'aceptar':
            prestamo.estado = 'Activo'
            messages.success(request, f'¡El préstamo #{prestamo_id} ha sido Aprobado exitosamente!')
        elif accion == 'rechazar':
            prestamo.estado = 'Rechazado'
            messages.error(request, f'El préstamo #{prestamo_id} ha sido Rechazado.')
            
        prestamo.save() 
        
    except Prestamos.DoesNotExist:
        messages.error(request, 'Préstamo no encontrado.')
        
    return redirect('vista_colaborador')


# 6. LA VISTA PARA PAGAR EL PRÉSTAMO
def pagar_prestamo(request, prestamo_id):
    if 'usuario_id' not in request.session:
        return redirect('login')
        
    usuario_id = request.session['usuario_id']
    cliente_actual = Clientes.objects.get(id_usuario=usuario_id)
    
    try:
        prestamo = Prestamos.objects.get(id_prestamo=prestamo_id, id_cliente=cliente_actual.id_cliente)
        # Tomamos la primera cuenta bancaria del cliente para sacar el dinero de ahí
        cuenta = Cuentas.objects.filter(id_cliente=cliente_actual.id_cliente).first()
        
        if not cuenta:
            messages.error(request, 'No tienes una cuenta activa para realizar el pago.')
            return redirect('vista_cliente')

        if request.method == 'POST':
            monto_pago = Decimal(request.POST.get('monto_pago'))
            
            # Validaciones de seguridad
            if monto_pago <= 0:
                messages.error(request, 'El monto debe ser mayor a Q 0.00.')
            elif monto_pago > cuenta.saldo:
                messages.error(request, 'Saldo insuficiente en tu cuenta bancaria.')
            elif monto_pago > prestamo.saldo_pendiente:
                messages.error(request, 'El monto es mayor al saldo pendiente del préstamo.')
            else:
                # 1. Descontamos el dinero de la cuenta
                cuenta.saldo -= monto_pago
                cuenta.save()
                
                # 2. Descontamos la deuda del préstamo
                prestamo.saldo_pendiente -= monto_pago
                if prestamo.saldo_pendiente <= 0:
                    prestamo.estado = 'Pagado' # Si ya no debe nada, cambiamos el estado
                prestamo.save()
                
                # 3. Guardamos el recibo en la tabla Pagos
                nuevo_pago = Pagos(
                    id_prestamo=prestamo,
                    monto_pagado=monto_pago,
                    fecha_pago=date.today()
                )
                nuevo_pago.save()
                
                messages.success(request, f'¡Abono de Q {monto_pago} realizado exitosamente al préstamo #{prestamo.id_prestamo}!')
                return redirect('vista_cliente')
                
    except Prestamos.DoesNotExist:
        messages.error(request, 'Préstamo no encontrado.')
        return redirect('vista_cliente')
        
    return render(request, 'pagar_prestamo.html', {'prestamo': prestamo, 'cuenta': cuenta})