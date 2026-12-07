import os, django, re
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import Client
from apps.accounts.models import User
from apps.inventory.models import Equipment
from apps.infrastructure.models import Server, VirtualMachine
from apps.vault.models import Credential

c = Client()
c.login(username='admin', password='ChangeMe-2026')

print('=== VERIFY DELETE OPERATION ===')
print()

# Get an equipment object
eq = Equipment.objects.first()
if not eq:
    print('No equipment to test')
    import sys
    sys.exit(0)

print(f'Equipment to delete: {eq.name} (pk={eq.pk})')
print(f'Count before: {Equipment.objects.count()}')

# GET the delete page to see the form
r = c.get(f'/admin/inventory/equipment/{eq.pk}/delete/')
print(f'GET status: {r.status_code}')

content = r.content.decode()

# Extract CSRF token
csrf_match = None
for line in content.split('\n'):
    if 'csrfmiddlewaretoken' in line.lower():
        csrf_match = re.search(r'value="([^"]*)"', line)
        if csrf_match:
            break

if csrf_match:
    csrf = csrf_match.group(1)
    print(f'CSRF token: {csrf[:20]}...')
    
    # POST with proper form data
    post_data = {'csrfmiddlewaretoken': csrf, 'post': 'yes'}
    r = c.post(f'/admin/inventory/equipment/{eq.pk}/delete/', post_data)
    print(f'POST status: {r.status_code}')
    print(f'Redirect: {r.get("Location", "N/A") if r.status_code == 302 else "N/A"}')
    print(f'Count after: {Equipment.objects.count()}')
    print(f'Deleted: {Equipment.objects.filter(pk=eq.pk).count() == 0}')
else:
    print('Could not find CSRF token')
    # Try posting without CSRF
    r = c.post(f'/admin/inventory/equipment/{eq.pk}/delete/', {'post': 'yes'})
    print(f'POST status (no CSRF): {r.status_code}')
    print(f'Redirect: {r.get("Location", "N/A") if r.status_code == 302 else "N/A"}')
    print(f'Count after: {Equipment.objects.count()}')