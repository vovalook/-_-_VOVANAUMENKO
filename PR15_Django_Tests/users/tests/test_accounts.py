from django.urls import reverse


def test_registration_and_session(db, client, django_user_model):
    password = 'Test-only_74!rose'
    data = dict(username='gardener', name='Садовод', email='g@example.invalid',
                password1=password, password2=password)
    response = client.post(reverse('register'), data)
    assert response.url == reverse('register_done')
    user = django_user_model.objects.get(username='gardener')
    assert user.password != password
    assert user.check_password(password)
    client.post(reverse('login'), {'username': user.username, 'password': password})
    assert client.get(reverse('profile')).wsgi_request.user == user
    client.post(reverse('logout'))
    assert client.get(reverse('profile')).wsgi_request.user.is_anonymous
