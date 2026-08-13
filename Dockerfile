FROM odoo:18

USER root

# Dependances systeme additionnelles si besoin
# RUN apt-get update && apt-get install -y --no-install-recommends \
#     package-example \
#     && rm -rf /var/lib/apt/lists/*

# Dependances Python additionnelles si besoin
# COPY requirements.txt /tmp/
# RUN pip3 install --no-cache-dir -r /tmp/requirements.txt

USER odoo
