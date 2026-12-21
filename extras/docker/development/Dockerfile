#
# Docker file for the development environment
#
# Please consult https://wger.readthedocs.io/en/latest/development/backend.html
# on how to use and start it.

FROM wger/server:latest

USER root

WORKDIR /home/wger/src
# sass is pinned to the 1.x line: Dart Sass 2.0.0 (2026-12-16) removed the global
# color functions (red(), green(), ...) that Bootstrap 5.3.x still calls, so an
# unpinned install fails with 'Undefined operation "red(#...) > 0"'.
RUN wget -O- https://deb.nodesource.com/setup_22.x | bash - \
    && apt update \
    && apt install --no-install-recommends -y \
        git \
        vim \
        nodejs \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* \
    && npm install -g sass@1.109.0

USER wger
COPY --chown=wger:wger . /home/wger/src
RUN npm install \
    && npm run build:css:sass \
    && pip3 install --break-system-packages --user --group dev --editable .
