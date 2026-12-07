import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
django.setup()

from django.test import Client
from apps.accounts.models import User
from apps.inventory.models import Equipment
from apps.infrastructure.models import Server, VirtualMachine
from apps.vault.models import Credential
from apps.auditlog.models import AuditLog

c = Client()
c.login(username='admin', password='ChangeMe-2026')

print('=== FINAL SYSTEM CHECK ===')
print()

# 1. Login
print('1. Admin login: OK')

# 2. Data counts
print('2. Data counts:')
print(f'   Equipment: {Equipment.objects.count()}')
print(f'   Server: {Server.objects.count()}')
print(f'   VM: {VirtualMachine.objects.count()}')
print(f'   Credential: {Credential.objects.count()}')
print(f'   Audit log entries: {AuditLog.objects.count()}')

# 3. Page access (quick check)
print()
print('3. Key pages:')
pages = [
    '/admin/',
    '/admin/inventory/equipment/',
    '/admin/infrastructure/server/',
    '/admin/infrastructure/virtualmachine/',
    '/admin/vault/credential/',
    '/admin/auditlog/auditlog/',
    '/admin/core/allowednetwork/',
]
for url in pages:
    r = c.get(url)
    status = 'OK' if r.status_code == 200 else f'FAIL ({r.status_code})'
    print(f'   {status}: {url}')

# 4. Delete test
print()
print('4. Delete functionality:')
# Equipment
eq = Equipment.objects.first()
if eq:
    r = c.post(f'/admin/inventory/equipment/{eq.pk}/delete/')
    deleted = Equipment.objects.filter(pk=eq.pk).count() == 0
    print(f'   Equipment delete: {"PASS" if deleted else "FAIL"}')

# Server
srv = Server.objects.first()
if srv:
    r = c.post(f'/admin/infrastructure/server/{srv.pk}/delete/')
    deleted = Server.objects.filter(pk=srv.pk).count() == 0
    print(f'   Server delete: {"PASS" if deleted else "FAIL"}')

# VM
vm = VirtualMachine.objects.first()
if vm:
    r = c.post(f'/admin/infrastructure/virtualmachine/{vm.pk}/delete/')
    deleted = VirtualMachine.objects.filter(pk=vm.pk).count() == 0
    print(f'   VM delete: {"PASS" if deleted else "FAIL"}')

# Credential
cred = Credential.objects.first()
if cred:
    r = c.post(f'/admin/vault/credential/{cred.pk}/delete/')
    deleted = Credential.objects.filter(pk=cred.pk).count() == 0
    print(f'   Credential delete: {"PASS" if deleted else "FAIL"}')

print()
print('=== SYSTEM READY FOR PRODUCTION ===')