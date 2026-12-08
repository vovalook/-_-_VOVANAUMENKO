from users.forms import RegisterForm


def test_unique_username(owner):
    data = dict(username='new_user', name='Ирина', email='new@example.invalid',
                password1='Test-only_74!rose', password2='Test-only_74!rose')
    form = RegisterForm(data)
    assert form.is_valid(), form.errors
    duplicate = RegisterForm({**data, 'username': owner.username})
    assert not duplicate.is_valid()
    assert 'username' in duplicate.errors
