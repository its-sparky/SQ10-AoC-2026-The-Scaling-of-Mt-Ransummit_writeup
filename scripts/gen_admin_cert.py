import datetime
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID, ObjectIdentifier
from pyasn1.type.char import UTF8String
from pyasn1.codec.der import encoder as der_encoder


def _der_len(n):
    if n < 0x80:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, 'big')
    return bytes([0x80 | len(b)]) + b


def _tlv(tag, content):
    return bytes([tag]) + _der_len(len(content)) + content


def build_sid_ext_value(sid_str):
    oid_content = bytes.fromhex('2b060104018237190201')
    oid_tlv = _tlv(0x06, oid_content)
    octet = _tlv(0x04, sid_str.encode())
    explicit = _tlv(0xA0, octet)
    other_name = _tlv(0xA0, oid_tlv + explicit)
    return _tlv(0x30, other_name)

PRINCIPAL_NAME = ObjectIdentifier("1.3.6.1.4.1.311.20.2.3")
NTDS_CA_SECURITY_EXT = ObjectIdentifier("1.3.6.1.4.1.311.25.2")
UPN = "Administrator@ransommit.summit"
SID_STR = "S-1-5-21-[redacted]"
CRL_URL = "http://192.168.140.31/crl/root2.crl"
AIA_URL = "http://192.168.140.31/crl/ca2.crt"

ca_key = serialization.load_pem_private_key(open("ca2.key", "rb").read(), password="[redacted]")
ca_cert = x509.load_pem_x509_certificate(open("ca2.pem", "rb").read())

sid_ext = x509.UnrecognizedExtension(NTDS_CA_SECURITY_EXT, build_sid_ext_value(SID_STR))
upn_der = der_encoder.encode(UTF8String(UPN.encode()))
san = x509.SubjectAlternativeName([x509.OtherName(PRINCIPAL_NAME, upn_der)])
cdp = x509.CRLDistributionPoints([
    x509.DistributionPoint(
        full_name=[x509.UniformResourceIdentifier(CRL_URL)],
        relative_name=None, reasons=None, crl_issuer=None,
    )
])
aia = x509.AuthorityInformationAccess([
    x509.AccessDescription(
        x509.oid.AuthorityInformationAccessOID.CA_ISSUERS,
        x509.UniformResourceIdentifier(AIA_URL),
    )
])

cli_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
cli_subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Administrator")])
cli_cert = (
    x509.CertificateBuilder()
    .subject_name(cli_subject)
    .issuer_name(ca_cert.subject)
    .public_key(cli_key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(datetime.datetime(2026, 1, 1))
    .not_valid_after(datetime.datetime(2032, 1, 1))
    .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
    .add_extension(
        x509.KeyUsage(
            digital_signature=True, content_commitment=False, key_encipherment=True,
            data_encipherment=False, key_agreement=False, key_cert_sign=False,
            crl_sign=False, encipher_only=False, decipher_only=False,
        ),
        critical=True,
    )
    .add_extension(
        x509.ExtendedKeyUsage([
            ExtendedKeyUsageOID.CLIENT_AUTH,
            ObjectIdentifier("1.3.6.1.4.1.311.20.2.2"),
            ObjectIdentifier("1.3.6.1.5.2.3.4"),
        ]),
        critical=False,
    )
    .add_extension(san, critical=False)
    .add_extension(sid_ext, critical=False)
    .add_extension(cdp, critical=False)
    .add_extension(aia, critical=False)
    .add_extension(x509.SubjectKeyIdentifier.from_public_key(cli_key.public_key()), critical=False)
    .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
    .sign(ca_key, hashes.SHA256())
)

open("admin500.pem", "wb").write(cli_cert.public_bytes(serialization.Encoding.PEM))
open("admin500.key", "wb").write(cli_key.private_bytes(
    serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()))
pfx = pkcs12.serialize_key_and_certificates(
    b"admin500", cli_key, cli_cert, [ca_cert], serialization.BestAvailableEncryption(b"[redacted]"))
open("admin500.pfx", "wb").write(pfx)
print("ADMIN_SHA1:", cli_cert.fingerprint(hashes.SHA1()).hex())
print("PFX_LEN:", len(pfx))
