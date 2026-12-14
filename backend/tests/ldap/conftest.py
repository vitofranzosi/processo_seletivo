import shutil
import socket
import subprocess
import time
from dataclasses import dataclass

import pytest


@dataclass(frozen=True)
class ServidorLDAP:
    ldap_uri: str
    ldaps_uri: str
    ca: str
    segredo: str
    admin_dn: str
    admin_senha: str
    base_dn: str
    bind_dn: str


def _porta_livre():
    with socket.socket() as servidor:
        servidor.bind(("127.0.0.1", 0))
        return servidor.getsockname()[1]


def _esperar_porta(porta, processo, registro):
    limite = time.monotonic() + 5
    while time.monotonic() < limite:
        with socket.socket() as cliente:
            if cliente.connect_ex(("127.0.0.1", porta)) == 0:
                return
        if processo.poll() is not None:
            break
        time.sleep(0.05)
    # O motivo vem do próprio slapd: sem ele, a falha no CI não distingue perfil de segurança,
    # configuração recusada e porta ocupada. O servidor é sintético, e o registro não tem segredo.
    raise RuntimeError(
        f"slapd sintético não abriu a porta esperada (código {processo.poll()}): "
        f"{registro.read_text(encoding='utf-8', errors='replace')[-2000:]}"
    )


@pytest.fixture(scope="session")
def servidor_ldap(tmp_path_factory):
    exigidos = ("slapd", "slapadd", "openssl")
    if any(shutil.which(comando) is None for comando in exigidos):
        pytest.skip("slapd e openssl são exigidos para a prova local de protocolo")

    raiz = tmp_path_factory.mktemp("slapd-186")
    dados = raiz / "dados"
    dados.mkdir()
    ca = raiz / "certificado.pem"
    chave = raiz / "chave.pem"
    segredo = raiz / "senha-tecnica"
    segredo.write_text("senha-servico", encoding="utf-8")
    segredo.chmod(0o600)
    openssl = raiz / "openssl.cnf"
    openssl.write_text(
        """[req]
distinguished_name=dn
x509_extensions=ext
prompt=no
[dn]
CN=localhost
[ext]
subjectAltName=DNS:localhost,IP:127.0.0.1
basicConstraints=CA:TRUE
keyUsage=digitalSignature,keyEncipherment,keyCertSign
""",
        encoding="utf-8",
    )
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "1",
            "-keyout",
            str(chave),
            "-out",
            str(ca),
            "-config",
            str(openssl),
        ],
        check=True,
        capture_output=True,
    )
    chave.chmod(0o600)

    configuracao = raiz / "slapd.conf"
    configuracao.write_text(
        f"""include /etc/ldap/schema/core.schema
include /etc/ldap/schema/cosine.schema
include /etc/ldap/schema/inetorgperson.schema
pidfile {raiz / "slapd.pid"}
argsfile {raiz / "slapd.args"}
TLSCertificateFile {ca}
TLSCertificateKeyFile {chave}
TLSCACertificateFile {ca}
modulepath /usr/lib/ldap
moduleload back_mdb
database mdb
maxsize 1073741824
suffix "dc=example,dc=test"
rootdn "cn=admin,dc=example,dc=test"
rootpw senha-admin
directory {dados}
access to attrs=userPassword
  by anonymous auth
  by self write
  by * none
access to attrs=entry,uid,employeeNumber,displayName,mail
  by dn.exact="cn=servico,dc=example,dc=test" read
  by self read
  by * none
access to *
  by dn.exact="cn=servico,dc=example,dc=test" read
  by * none
""",
        encoding="utf-8",
    )
    carga = raiz / "carga.ldif"
    carga.write_text(
        """dn: dc=example,dc=test
objectClass: top
objectClass: domain
dc: example

dn: cn=servico,dc=example,dc=test
objectClass: inetOrgPerson
cn: servico
sn: servico
uid: servico
userPassword: senha-servico

dn: uid=ana,dc=example,dc=test
objectClass: inetOrgPerson
cn: Ana
sn: Silva
displayName: Ana Silva
uid: ana
mail: ana@example.test
employeeNumber: identificador-estavel-ana
userPassword: senha-ana

dn: uid=duplicada-1,dc=example,dc=test
objectClass: inetOrgPerson
cn: Conta Um
sn: Um
displayName: Conta Um
uid: duplicada
mail: um@example.test
employeeNumber: identificador-um
userPassword: senha-um

dn: uid=duplicada-2,dc=example,dc=test
objectClass: inetOrgPerson
cn: Conta Dois
sn: Dois
displayName: Conta Dois
uid: duplicada
mail: dois@example.test
employeeNumber: identificador-dois
userPassword: senha-dois
""",
        encoding="utf-8",
    )
    subprocess.run(
        ["slapadd", "-f", str(configuracao), "-l", str(carga)],
        check=True,
        capture_output=True,
    )
    porta_ldap, porta_ldaps = _porta_livre(), _porta_livre()
    registro = raiz / "slapd.log"
    saida = registro.open("w", encoding="utf-8")
    processo = subprocess.Popen(
        [
            "slapd",
            "-f",
            str(configuracao),
            "-h",
            f"ldap://127.0.0.1:{porta_ldap} ldaps://127.0.0.1:{porta_ldaps}",
            # `-d 32768` (o nível "none") mantém o slapd em primeiro plano e escreve só as
            # mensagens sem categoria, as das falhas que impedem a subida.
            "-d",
            "32768",
        ],
        stdout=saida,
        stderr=subprocess.STDOUT,
    )
    try:
        _esperar_porta(porta_ldap, processo, registro)
        _esperar_porta(porta_ldaps, processo, registro)
        yield ServidorLDAP(
            ldap_uri=f"ldap://127.0.0.1:{porta_ldap}",
            ldaps_uri=f"ldaps://127.0.0.1:{porta_ldaps}",
            ca=str(ca),
            segredo=str(segredo),
            admin_dn="cn=admin,dc=example,dc=test",
            admin_senha="senha-admin",
            base_dn="dc=example,dc=test",
            bind_dn="cn=servico,dc=example,dc=test",
        )
    finally:
        processo.terminate()
        try:
            processo.wait(timeout=5)
        except subprocess.TimeoutExpired:
            processo.kill()
            # Sob a suíte PostgreSQL completa, os quatro workers podem disputar disco durante o
            # teardown. SIGKILL já tornou o processo incapaz de atender; este prazo maior serve
            # apenas para o pai ser escalonado e colher o filho, não prolonga o servidor LDAP.
            processo.wait(timeout=30)
        saida.close()
