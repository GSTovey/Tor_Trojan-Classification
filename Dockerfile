FROM continuumio/miniconda3:24.11.1-0

WORKDIR /app

COPY environment.yml /app/environment.yml
RUN conda env create -f /app/environment.yml
RUN conda config --system --set auto_activate_base false
RUN printf "\nconda activate tor-trojan-classification\n" >> /root/.bashrc

ENV PATH=/opt/conda/envs/tor-trojan-classification/bin:$PATH
ENV PYTHONUNBUFFERED=1
ENV LOKY_MAX_CPU_COUNT=1

COPY code /app/code
COPY data /app/data

CMD ["tail", "-f", "/dev/null"]
