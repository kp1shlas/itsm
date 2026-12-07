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

print('=== Testing delete on all models ===\n')

# Function to test delete
def test_delete(model_name, url_pattern, queryset):
    obj = queryset.first()
    if not obj:
        print(f'{model_name}: No objects to test')
        return
    
    print(f'{model_name}: {obj} (pk={obj.pk})')
    print(f'  Before count: {queryset.count()}')
    
    # GET delete page
    r = c.get(url_pattern.format(obj.pk))
    if r.status_code != 200:
        print(f'  GET failed: {r.status_code}')
        return
    
    content = r.content.decode()
    
    # Extract CSRF token
    import re
    csrf_match = re.search(r'name="csrfmiddlewaretoken" value="([^"]*)"', content)
    csrf = csrf_match.group(1) if csrf_match else ''
    
    # POST with proper form data
    post_data = {'csrfmiddlewaretoken': csrf, 'post': 'yes'}
    r = c.post(url_pattern.format(obj.pk), post_data)
    
    print(f'  POST status: {r.status_code}')
    if r.status_code == 302:
        print(f'  Redirect: {r.get("Location", "N/A")[:60]}')
        print(f'  After count: {queryset.count()}')
    elif r.status_code == 200:
        print(f'  FAILED - returned 200')
        # Check for errors
        content2 = r.content.decode()
        if 'errornote' in content2:
            start = content2.find('errornote')
            end = content2.find('</div>', start)
            if end > 0:
                print(f'  Error: {content2[start:end+6][:200]}')
        print(f'  After count: {queryset.count()}')
    else:
        print(f'  After count: {queryset.count()}')

# Test all
test_delete('Equipment', '/admin/inventory/equipment/{}/delete/', Equipment.objects)
test_delete('Server', '/admin/infrastructure/server/{}/delete/', Server.objects)
test_delete('VM', '/admin/infrastructure/virtualmachine/{}/delete/', VirtualMachine.objects)
test_delete('Credential', '/admin/vault/credential/{}/delete/', Credential.objects)

print('\n=== All tests completed ===')