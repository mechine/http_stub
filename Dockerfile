FROM --platform=linux/amd64 quay.io/centos/centos:stream9-minimal

RUN microdnf install -y python3 python3-pip && \
    microdnf clean all && \
    rm -rf /var/cache/yum

WORKDIR /app

COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

COPY app.py config.py ./
COPY core/ core/
COPY routes/ routes/
COPY executors/ executors/

RUN mkdir -p /data/executors /data/resources
VOLUME /data

ENV STUB_DATA_DIR=/data
ENV STUB_PORT=8080
EXPOSE 8080

CMD ["python3", "app.py"]
