# Tamamen özgür araç zinciri: Debian sid'in python3-torch paketi (genel BLAS ABI) + OpenBLAS; MKL yok.
FROM debian:sid@sha256:e276677157e13bc51ea5b8651f54ad28883f503cc37b3e3af2c4b6cc2f4efe7b
RUN apt-get update && apt-get install -y --no-install-recommends python3-torch=2.14.1+dfsg-1+b1 libopenblas0 libopenblas0-pthread python3-numpy procps && \
    update-alternatives --set libblas.so.3-x86_64-linux-gnu /usr/lib/x86_64-linux-gnu/openblas-pthread/libblas.so.3 && \
    update-alternatives --set liblapack.so.3-x86_64-linux-gnu /usr/lib/x86_64-linux-gnu/openblas-pthread/liblapack.so.3 && \
    dpkg-query -W > /paketler.txt && rm -rf /var/lib/apt/lists/*
