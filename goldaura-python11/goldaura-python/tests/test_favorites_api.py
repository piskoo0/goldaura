def test_toggle_favorite(app, client, auth_client):
    # auth_client fixture should log in a regular user
    # pick a product
    rv = client.get('/boutique')
    assert rv.status_code == 200
    # find a product id
    db = app.get_db()
    pid = db.execute('SELECT id FROM products LIMIT 1').fetchone()['id']

    rv = client.post(f'/favoris/toggle/{pid}', headers={'X-Requested-With': 'XMLHttpRequest'})
    assert rv.status_code == 200
    j = rv.get_json()
    assert 'favorite' in j
    # toggle again
    rv2 = client.post(f'/favoris/toggle/{pid}', headers={'X-Requested-With': 'XMLHttpRequest'})
    assert rv2.status_code == 200
    j2 = rv2.get_json()
    assert 'favorite' in j2