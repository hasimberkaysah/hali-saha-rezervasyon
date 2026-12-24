from functools import wraps

from flask import flash, redirect, session, url_for


def giris_gerekli(f):
    @wraps(f) #f nin adını korur
    def sarmal(*args,**kwargs):
        if not session.get("kullanici_id"):
            flash("Bu sayfa için giriş yapmalısınız","error")
            return redirect(url_for("auth.giris")) #giriş sayfasına yönlendirir
        return f(*args,**kwargs)
    return sarmal