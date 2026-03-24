import logging
from flask import render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app.profile import bp
from app.profile.forms import EditProfileForm, ChangePasswordForm
from app.extensions import db

logger = logging.getLogger(__name__)


@bp.route('/', methods=['GET', 'POST'])
@login_required
def view_profile():
    edit_form = EditProfileForm(prefix='edit')
    pwd_form = ChangePasswordForm(prefix='pwd')

    # Pre-fill edit form with current values on GET
    if edit_form.submit.data and edit_form.validate_on_submit():
        current_user.name = edit_form.name.data.strip()
        current_user.email = edit_form.email.data.lower().strip()
        db.session.commit()
        logger.info(f'Profile updated for {current_user.email}')
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('profile.view_profile'))

    if pwd_form.submit.data and pwd_form.validate_on_submit():
        if not current_user.check_password(pwd_form.current_password.data):
            flash('Current password is incorrect.', 'danger')
        else:
            current_user.set_password(pwd_form.new_password.data)
            db.session.commit()
            logger.info(f'Password changed for {current_user.email}')
            flash('Password changed successfully.', 'success')
        return redirect(url_for('profile.view_profile'))

    # Pre-fill edit form fields on GET
    if not edit_form.submit.data:
        edit_form.name.data = current_user.name
        edit_form.email.data = current_user.email

    return render_template('profile/profile.html',
                           edit_form=edit_form,
                           pwd_form=pwd_form)
