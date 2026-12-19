# SteamRoller

[English README](README.md)

<p align="center">
  <img src="docs/assets/steamroller-banner.jpeg"
       alt="SteamRoller — validazione automatizzata RHEL"
       width="900">
</p>

SteamRoller è uno strumento Ansible orientato agli operatori per valutare
sistemi remoti Red Hat Enterprise Linux 7.0-7.9, RHEL 8.0-8.10 e RHEL 9.
RHEL 10 è la piattaforma consigliata per il control node. L'utilizzo operativo
attuale comprende control node RHEL 8.10 e RHEL 10.3.

Versione corrente: **0.3.5**

## Funzionalità principali

- inventari multi-host con creazione, aggiunta, eliminazione ed elenco;
- verifica SSH, Python Ansible ed esecuzione come root;
- profili per chiavi SSH con rilevamento automatico della chiave privata;
- controlli RHEL, kernel, uptime, DNF/RPM, disco, inode locali, fstab, rete e
  systemd;
- rilevamento automatico Red Hat CDN/Satellite e Simple Content Access;
- evidenze Organization, Lifecycle Environment, Content View e repository;
- rilevamento di file `.repo` personalizzati e quarantena esplicita con backup;
- pacchetti PostgreSQL, provenienza, aggiornamenti disponibili e PGDATA;
- reboot controllato e sequenziale con validazione PRE/POST;
- aggiornamento DNF interattivo di un singolo host;
- report per host in formato testo e JSON;
- completamento Bash per comandi, ambienti, host, RUN ID, opzioni e profili SSH;
- selezione ripetibile `--host` per connectivity, precheck e repository;
- soglie inode applicate soltanto ai filesystem locali;
- dettaglio completo degli errori `dnf check`;
- confronto locale di due precheck selezionati esplicitamente tramite RUN ID.

Il precheck confronta gli errori dei pacchetti con una simulazione read-only.
Se `dnf check` rileva una dipendenza preesistente ma
`dnf update --assumeno` risolve una transazione valida, il finding rimane
visibile come `WARNING`. Una simulazione o query aggiornamenti fallita rimane
`FAIL`. L'update reale richiede comunque l'autorizzazione esplicita
`--allow-dnf-check-failure`.

SteamRoller non esegue aggiornamenti unattended sull'intera flotta, non cambia
le assegnazioni Satellite e non coordina cluster o applicazioni HA.

## Requisiti

Control node:

- RHEL 10 consigliato;
- utilizzo operativo corrente su RHEL 10.3 e RHEL 8.10;
- RHEL 9 supportato;
- Ansible Core;
- Python 3 e PyYAML;
- client OpenSSH e `ping`;
- Git per l'installazione dai sorgenti.

RHEL 8.10 viene utilizzato come control node di compatibilità tramite checkout
dei sorgenti. Gli script rimangono compatibili con Python 3.6 di sistema. Per
nuove installazioni scegliere RHEL 10, salvo vincoli che richiedano RHEL 8.10.

## Installazione consigliata del control node RHEL 10

Verificare release, registrazione e repository:

```bash
cat /etc/redhat-release
subscription-manager identity
subscription-manager status
dnf repolist --enabled
```

Installare i pacchetti necessari:

```bash
dnf install -y \
  ansible-core \
  python3 \
  python3-pyyaml \
  git \
  openssh-clients \
  iputils \
  bash-completion
```

Scaricare e attivare SteamRoller:

```bash
cd /root
git clone https://github.com/markhawks/SteamRoller.git
cd SteamRoller
./setup/manual/install-source-path.sh
source /root/.bashrc
steamroller version
```

Il riferimento consigliato attualmente utilizzato è RHEL 10.3. La procedura
resta valida per RHEL 10 senza vincolare SteamRoller a una specifica minor.

## Control node RHEL 8.10

Verificare release e registrazione:

```bash
cat /etc/redhat-release
subscription-manager identity
subscription-manager status
```

Su un sistema registrato direttamente al CDN Red Hat, abilitare BaseOS e
AppStream:

```bash
subscription-manager repos \
  --enable=rhel-8-for-x86_64-baseos-rpms \
  --enable=rhel-8-for-x86_64-appstream-rpms
```

Se il control node è gestito da Satellite, pubblicare questi repository nella
Content View invece di abilitarli manualmente. Verificare quindi:

```bash
dnf repolist --enabled
```

Installare gli stessi requisiti della procedura RHEL 10. `rpm-build` serve
solamente per lo sviluppo del pacchetto RPM:

```bash
dnf install -y rpm-build
```

Installare SteamRoller dai sorgenti e verificare:

```bash
python3 --version
ansible --version
python3 -c 'import yaml; print(yaml.__version__)'
steamroller version
steamroller inventory list
```

Output versione previsto:

```text
0.3.5
```

## Sistemi gestiti

- RHEL 7.0-7.9 per assessment read-only;
- RHEL 8.0-8.10 e RHEL 9.x per assessment e update;
- accesso SSH;
- Python disponibile per Ansible;
- accesso root, utilizzato direttamente dalla versione corrente.

Sugli host RHEL 8, BaseOS e AppStream devono essere disponibili da CDN o
Satellite. Installare `yum-utils` quando manca il plugin per il reboot hint:

```bash
dnf install -y yum-utils
```

RHEL 7 usa YUM e il pacchetto `kernel`. Il precheck esegue `yum check`,
`yum check-update` e `yum update --assumeno`. `steamroller update` non supporta
intenzionalmente RHEL 7.

## Avvio rapido dai sorgenti

```bash
git clone https://github.com/markhawks/SteamRoller.git
cd SteamRoller
./setup/manual/install-source-path.sh
source /root/.bashrc
steamroller version
```

L'installer aggiunge il checkout al `PATH` di root, abilita il completamento
Bash, installa `strl`, crea un backup con timestamp di `.bashrc` e può essere
rieseguito in sicurezza.

I due nomi sono equivalenti:

```bash
steamroller version
strl version
strl inventory list
strl precheck ORION-LAB -q -sk foreman
```

Per un solo host:

```bash
strl connectivity ORION-LAB --host velora-db-a01.ops.example -q -sk foreman
strl precheck ORION-LAB --host velora-db-a01.ops.example -q -sk foreman
```

Ripetere `--host` per selezionare un sottoinsieme. SteamRoller valida ogni nome
rispetto all'inventario e limita esecuzione e report finale.

Per installazioni dai sorgenti, `strl` è un link gestito:

```text
/usr/local/bin/strl -> PROJECT_ROOT/bin/steamroller
```

L'installer non sovrascrive un comando `strl` estraneo. Verificare collisioni:

```bash
command -v strl
type -a strl
dnf provides '*/bin/strl'
```

Creare un inventario e un profilo SSH:

```bash
steamroller inventory create -i ORION-LAB \
  -h velora-db-a01.ops.example \
  -h velora-db-a02.ops.example

mkdir -p ssh-keys/foreman
cp /secure/path/id_rsa_foreman_proxy ssh-keys/foreman/
chmod 700 ssh-keys ssh-keys/foreman
chmod 600 ssh-keys/foreman/id_rsa_foreman_proxy
```

Eseguire connectivity e precheck:

```bash
steamroller connectivity ORION-LAB -q -sk foreman
steamroller precheck ORION-LAB -q -sk foreman
```

## Operazioni che modificano i sistemi

Il precheck normale è read-only. La quarantena repository avviene solo su
richiesta esplicita:

```bash
steamroller repo-off ORION-LAB -q -sk foreman
steamroller precheck ORION-LAB --repo-off -q -sk foreman
```

I file `.repo` personalizzati vengono copiati localmente prima dello
spostamento in `/etc/yum.repos.d/SteamRoller-RepoOff/RUN_ID/`.

Il reboot accetta uno o più host esatti e richiede una conferma contenente
l'elenco ordinato completo, salvo uso esplicito di `--confirm`:

```bash
steamroller reboot ORION-LAB \
  --host velora-db-a01.ops.example \
  --host velora-db-a02.ops.example \
  -sk foreman
```

Gli host vengono riavviati in sequenza (`serial: 1`). Ogni target deve essere
indicato con `--host`.

Update accetta un solo host, esegue il precheck, mostra la transazione DNF e
richiede la conferma nativa:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman
```

Il comando richiede un terminale interattivo, non dispone di quiet mode, salva
il log DNF, esegue controlli post-update e non riavvia automaticamente.

Alcuni errori di policy già valutati possono essere forzati con `-F` o
`--force`:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --force
```

Mount mancanti, spazio o inode insufficienti, lock DNF/RPM, sistemi non
supportati, repository obbligatori indisponibili e raccolte fallite rimangono
bloccanti. Un'esecuzione forzata non può terminare in PASS.

Per una dipendenza preesistente nota usare l'eccezione specifica:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --allow-dnf-check-failure
```

SteamRoller conserva il finding ed esegue `dnf update --assumeno`; prosegue
solo se DNF risolve una transazione valida.

Per proteggere una unit PostgreSQL vendor personalizzata:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --preserve-postgresql-unit restore
```

Usare `backup` per salvare e confrontare senza ripristinare. La soluzione
permanente consigliata è un override in
`/etc/systemd/system/postgresql.service.d/override.conf`.

## Report

I checkout dei sorgenti salvano i report in:

```text
reports/SERVER_NAME/RUN_ID/
```

Il precheck produce `precheck.txt`, `summary.json`, `checks.json` ed evidenze
su filesystem, mount, kernel, rete, repository, Satellite, systemd,
aggiornamenti e PostgreSQL. Update aggiunge transazione DNF e postcheck; reboot
conserva evidenze PRE e POST.

Elencare tutti i report o quelli di un host:

```bash
steamroller status
steamroller status --host db-a01.ops.example
```

Confrontare due precheck espliciti:

```bash
steamroller diff --host db-a01.ops.example \
  --from 20261218T090000Z \
  --to 20261219T090000Z
```

`--host`, `--from` e `--to` sono obbligatori. SteamRoller non sceglie
automaticamente i RUN ID ed entrambi vengono sempre mostrati.

## Configurazione e sicurezza

- configurazione globale: `config/steamroller.yml`;
- inventari: `inventories/ENVIRONMENT/hosts.yml`;
- configurazione ambiente: `inventories/ENVIRONMENT/steamroller.yml`;
- profili SSH: `ssh-keys/PROFILE/PRIVATE_KEY`;
- inventari reali, report, backup e chiavi private sono esclusi da Git;
- la verifica delle host key SSH rimane abilitata;
- i file repository vengono spostati solo su richiesta esplicita.

Mostrare la configurazione effettiva:

```bash
steamroller config ENVIRONMENT
```

Soglie uptime: 30 giorni per WARNING, 90 per HIGH WARNING e 200 per CRITICAL
WARNING.

## Documentazione

- [Guida operativa completa in italiano](docs/HOWTO.it.md)
- [Complete command HOWTO](docs/HOWTO.md)
- [Stato del progetto](PROJECT_STATUS.md)
- [Note di rilascio 0.3.5](docs/RELEASE_NOTES_0.3.5.md)
- [Utility di installazione manuale](setup/README.md)

## Layout previsto per l'installazione RPM

```text
/opt/steamroller/                    codice applicativo
/etc/steamroller/                    configurazione
/etc/steamroller/inventories/        inventari
/etc/steamroller/ssh-keys/           identità SSH gestite
/var/lib/steamroller/reports/        evidenze persistenti
/var/log/steamroller/                log operativi
/usr/bin/steamroller                 comando operatore
```

La produzione e validazione del pacchetto RPM rimangono differite fino
all'accettazione della serie 0.3 basata sui sorgenti.

## Licenza

Copyright (C) 2026 markhawks e contributori SteamRoller.

SteamRoller è software libero distribuito con licenza GNU Affero General
Public License, versione 3 o successiva (`AGPL-3.0-or-later`), senza garanzia.
Consultare [LICENSE](LICENSE) per i termini completi.
