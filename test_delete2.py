import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
django.setup()

from django.test import Client
from apps.accounts.models import User
from apps.inventory.models import Equipment
from apps.infrastructure.models import Server, VirtualMachine
from apps.vault.models import Credential

c = Client()
c.login(username='admin', password='ChangeMe-2026')

print('=== Testing delete on various models ===\n')

# Equipment
print('1. Equipment:')
eq = Equipment.objects.first()
if eq:
    r = c.post(f'/admin/inventory/equipment/{eq.pk}/delete/')
    print(f'   Status: {r.status_code}, Redirect: {r.get("Location", "N/A")}')
    print(f'   Remaining: {Equipment.objects.count()}')
else:
    print('   No equipment')

# Server
print('2. Server:')
srv = Server.objects.first()
if srv:
    r = c.post(f'/admin/infrastructure/server/{srv.pk}/delete/')
    print(f'   Status: {r.status_code}, Redirect: {r.get("Location", "N/A")[:60] if r.status_code == 302 else "N/A"}')
    print(f'   Remaining: {Server.objects.count()}')
else:
    print('   No server')

# VM
print('3. VM:')
vm = VirtualMachine.objects.first()
if vm:
    r = c.post(f'/admin/infrastructure/virtualmachine/{vm.pk}/delete/')
    print(f'   Status: {r.status_code}, Redirect: {r.get("Location", "N/A")[:60] if r.status_code == 302 else "N/A"}')
    print(f'   Remaining: {VirtualMachine.objects.count()}')
else:
    print('   No VM')

# Credential
print('4. Credential:')
cred = Credential.objects.first()
if cred:
    # Check if Credential has delete view
    print(f'   Trying credential delete...')
    r = c.post(f'/admin/vault/credential/{cred.pk}/delete/')
    print(f'   Status: {r.status_code}, Redirect: {r.get("Location", "N/A")[:60] if r.status_code == 302 else "N/A"}')
    print(f'   Remaining: {Credential.objects.count()}')
else:
    print('   No credential')