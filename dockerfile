FROM odoo:17.0

USER root

COPY requirements-extra.txt /tmp/requirements-extra.txt
RUN python3 -m pip --disable-pip-version-check install --no-cache-dir \
        --target=/opt/odoo-extra-python -r /tmp/requirements-extra.txt

# Extra dependencies are image-managed, separate from Odoo's distro packages.
ENV PYTHONPATH=/opt/odoo-extra-python

USER odoo

