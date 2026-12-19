# SteamRoller 0.3.5 — Guida operativa

[English version](HOWTO.md)

Questo documento descrive tutti i comandi SteamRoller disponibili nella
versione 0.3.5. Gli esempi presuppongono che i sorgenti siano in
`/root/SteamRoller` e che i comandi vengano eseguiti come `root`.

## Indice degli argomenti e dei comandi

1. [Installazione dai sorgenti e completamento Bash](#1-installazione-dai-sorgenti-e-completamento-bash) — `install-source-path.sh`, `steamroller`, `strl`
2. [Completamento Bash](#2-completamento-bash) — suggerimenti con `Tab`
3. [Profili delle chiavi SSH](#3-profili-delle-chiavi-ssh) — `-sk`, `--ssh-key`
4. [Versione](#4-versione) — `steamroller version`
5. [Gestione degli inventari](#5-gestione-degli-inventari) — `inventory create`, `add`, `del`, `list`
6. [Doctor](#6-doctor) — `steamroller doctor`
7. [Configurazione effettiva](#7-configurazione-effettiva) — `steamroller config`
8. [Connettività](#8-connettività) — `steamroller connectivity`
9. [Precheck](#9-precheck) — `steamroller precheck`
10. [Precheck con quarantena repository](#10-precheck-con-quarantena-repository) — `precheck --repo-off`
11. [Quarantena repository senza precheck](#11-quarantena-repository-senza-precheck) — `steamroller repo-off`
12. [Reboot controllato e sequenziale](#12-reboot-controllato-e-sequenziale) — `steamroller reboot`
13. [Aggiornamento DNF interattivo](#13-aggiornamento-dnf-interattivo-di-un-singolo-host) — `steamroller update`
14. [Stato e confronto dei report](#14-stato-dei-report) — `steamroller status`, `steamroller diff`
15. [Valori Satellite attesi](#15-valori-satellite-attesi-per-ambiente) — configurazione per ambiente
16. [Diagnostica Satellite standalone](#16-diagnostica-satellite-standalone) — `test_satellite_check.sh`
17. [Codici di uscita](#17-comportamento-dei-codici-di-uscita) — risultati e gestione degli errori

### Sintassi completa dei comandi

`strl` accetta la stessa sintassi di `steamroller`:

```text
steamroller version
steamroller doctor ENVIRONMENT
steamroller config [ENVIRONMENT]
steamroller inventory {create|add|del|list} [opzioni]
steamroller connectivity ENVIRONMENT [--host HOST ...] [-q|--quiet] [-sk|--ssh-key CHIAVE_O_PROFILO]
steamroller precheck ENVIRONMENT [--host HOST ...] [-q|--quiet] [--repo-off] [-sk|--ssh-key CHIAVE_O_PROFILO]
steamroller repo-off ENVIRONMENT [--host HOST ...] [-q|--quiet] [-sk|--ssh-key CHIAVE_O_PROFILO]
steamroller reboot ENVIRONMENT --host HOST [--host HOST ...] [-q|--quiet] [-sk|--ssh-key CHIAVE_O_PROFILO] [--confirm] [--timeout SECONDI]
steamroller update ENVIRONMENT --host HOST [-sk|--ssh-key CHIAVE_O_PROFILO] [-F|--force] [--allow-dnf-check-failure] [--preserve-postgresql-unit {backup|restore}]
steamroller status [--host HOST]
steamroller diff --host HOST --from RUN_ID --to RUN_ID
```

## 1. Installazione dai sorgenti e completamento Bash

RHEL 10 è la piattaforma consigliata per il control node; il riferimento
attualmente utilizzato è RHEL 10.3. SteamRoller viene usato operativamente
anche da un checkout dei sorgenti su RHEL 8.10 e rimane compatibile con il suo
Python 3.6 di sistema. RHEL 9 è supportato. Installare i requisiti con:

```bash
dnf install -y ansible-core python3 python3-pyyaml git openssh-clients \
  iputils bash-completion
```

Installare i comandi dai sorgenti:

```bash
cd /root/SteamRoller
./setup/manual/install-source-path.sh
source /root/.bashrc
```

Verificare l'installazione:

```bash
command -v steamroller
steamroller version
```

Versione prevista:

```text
0.3.5
```

Lo script di installazione può essere eseguito più volte. Sostituisce il
blocco gestito in `.bashrc`, crea un backup con timestamp e installa il comando
breve:

```text
/usr/local/bin/strl
```

`strl` accetta gli stessi argomenti e lo stesso completamento Bash di
`steamroller`:

```bash
strl version
strl inventory list
strl precheck ORION-LAB -q -sk foreman
```

Se `strl` appartiene già a un altro programma, l'installazione si interrompe
senza modificare la configurazione. Per rimuovere il blocco gestito e il link:

```bash
./setup/manual/install-source-path.sh --remove
source /root/.bashrc
```

## 2. Completamento Bash

Premere due volte `Tab` dopo comandi e opzioni:

```text
steamroller <Tab><Tab>
steamroller precheck <Tab><Tab>
steamroller reboot ENVIRONMENT --host <Tab><Tab>
steamroller precheck ENVIRONMENT -sk <Tab><Tab>
```

Il completamento propone comandi, ambienti, host degli inventari, profili SSH,
RUN ID e opzioni appropriate al contesto.

## 3. Profili delle chiavi SSH

Creare una directory per ogni identità sotto `ssh-keys/`:

```bash
mkdir -p ssh-keys/foreman
cp /secure/path/id_rsa_foreman_proxy ssh-keys/foreman/
chmod 700 ssh-keys ssh-keys/foreman
chmod 600 ssh-keys/foreman/id_rsa_foreman_proxy
```

Ogni profilo deve contenere esattamente una chiave privata. I file pubblici
`.pub` vengono ignorati. Se esiste una sola chiave privata tra tutti i profili,
la selezione è automatica. Con più profili usare una delle due forme:

```bash
-sk foreman
--ssh-key foreman
```

Rimane valido anche il percorso diretto:

```bash
--ssh-key /secure/path/id_ed25519
```

Variabili d'ambiente:

```text
STEAMROLLER_SSH_KEY          profilo o selettore predefinito
STEAMROLLER_SSH_KEY_ROOT     directory alternativa delle chiavi gestite
```

## 4. Versione

```bash
steamroller version
```

Mostra la versione installata o presente nel checkout dei sorgenti.

## 5. Gestione degli inventari

### Creare un inventario

```bash
steamroller inventory create \
  -i ORION-LAB \
  -h velora-db-a01.ops.example \
  -h velora-db-a02.ops.example
```

Valori predefiniti:

```text
Porta SSH: 22
Utente SSH: root
```

Per modificare entrambi i valori per tutti gli host del comando:

```bash
steamroller inventory create \
  -i NEBULA-LAB \
  -h caelix-app-a01.ops.example \
  -h caelix-app-a02.ops.example \
  -p 2222 \
  -u operator
```

Prima di scrivere l'inventario, SteamRoller esegue il ping di ogni hostname e
ne ricava l'indirizzo IPv4. L'operazione è atomica: se un controllo fallisce,
non viene scritto nessun host.

### Aggiungere host

```bash
steamroller inventory add \
  -i ORION-LAB \
  -h velora-db-a03.ops.example \
  -h velora-db-a04.ops.example
```

Sono supportate le opzioni `-p` e `-u` come per `create`. Gli alias già
presenti vengono rifiutati.

### Eliminare host

```bash
steamroller inventory del \
  -i ORION-LAB \
  -h velora-db-a03.ops.example \
  -h velora-db-a04.ops.example
```

Tutti gli host richiesti devono esistere; in caso contrario non viene rimosso
alcun host.

### Elencare gli inventari

```bash
steamroller inventory list
```

### Elencare host e indirizzi IP di un inventario

```bash
steamroller inventory list ORION-LAB
```

## 6. Doctor

```bash
steamroller doctor ORION-LAB
```

Controlla gli eseguibili locali, la leggibilità della configurazione e la
sintassi dell'inventario senza contattare i server gestiti.

## 7. Configurazione effettiva

```bash
steamroller config ORION-LAB
```

Se l'ambiente non è indicato viene utilizzato `dev`:

```bash
steamroller config
```

Le impostazioni globali provengono da `config/steamroller.yml`. Le impostazioni
facoltative in `inventories/ENVIRONMENT/steamroller.yml` sovrascrivono quelle
globali per l'ambiente selezionato. I valori protetti a runtime, come la root
dei report e il RUN ID, non possono essere sovrascritti dal file dell'ambiente.

Soglie uptime predefinite:

```yaml
steamroller_uptime_warning_days: 30
steamroller_uptime_high_days: 90
steamroller_uptime_critical_days: 200
```

Il precheck segnala `WARNING` dal giorno 30, `HIGH WARNING` dal giorno 90 e
`CRITICAL WARNING` dal giorno 200. Ogni livello diverso da PASS include il
comando SteamRoller completo suggerito per il reboot.

## 8. Connettività

```bash
steamroller connectivity ORION-LAB -sk foreman
```

La modalità quiet nasconde i task Ansible ma mostra sempre il riepilogo finale:

```bash
steamroller connectivity ORION-LAB -q -sk foreman
```

Il comando verifica SSH, Python per Ansible, esecuzione come root, hostname e
FQDN per ogni host dell'inventario. Gli host non raggiungibili rimangono
visibili come errori.

Per controllare un solo host:

```bash
strl connectivity ORION-LAB --host velora-db-a01.ops.example -q -sk foreman
```

Usare `--host <Tab><Tab>` per mostrare gli host dell'ambiente selezionato.

## 9. Precheck

```bash
steamroller precheck ORION-LAB -q -sk foreman
```

Per controllare un host o un sottoinsieme:

```bash
strl precheck ORION-LAB --host velora-db-a01.ops.example -q -sk foreman
strl precheck ORION-LAB \
  --host velora-db-a01.ops.example \
  --host velora-app-a01.ops.example \
  -q -sk foreman
```

Ogni hostname viene validato rispetto all'inventario. L'esecuzione e il report
finale includono solamente gli host selezionati.

Il precheck è read-only, salvo quando viene fornita esplicitamente l'opzione
`--repo-off`. Raccoglie:

- release RHEL e identità del relativo pacchetto;
- kernel attivo, installati, più recente e pianificato;
- gravità uptime e necessità di reboot;
- identità e repository RHSM/CDN/Satellite;
- stato DNF e aggiornamenti disponibili;
- pacchetti PostgreSQL, vendor, provenienza, versioni disponibili e PGDATA;
- spazio disco, inode dei filesystem locali, mount fstab e stato read-only;
- rete e NetworkManager;
- unit systemd attive, abilitate e fallite;
- file di configurazione repository personalizzati.

Sistemi operativi accettati:

```text
RHEL 7.0–7.9 (solo precheck/assessment)
RHEL 8.0–8.10
RHEL 9.x
```

Distribuzioni o versioni diverse producono un errore bloccante.

Su RHEL 7 SteamRoller usa automaticamente YUM, interroga il pacchetto `kernel`,
controlla la registrazione RHSM/Satellite ed esegue queste operazioni read-only:

```bash
yum -q check
yum -q check-update
LC_ALL=C yum update --assumeno
```

Il report conserva la simulazione completa e indica che l'host è gestito solo
in assessment. `steamroller update` rifiuta sempre gli host RHEL 7; gli
aggiornamenti devono essere eseguiti fuori da SteamRoller.

Su RHEL 8/9 il precheck confronta anche `dnf check` con il risultato read-only
di `dnf update --assumeno`. Un problema di dipendenza preesistente diventa un
warning spiegato solamente se DNF riesce a risolvere una transazione valida.
Il problema rimane visibile nei report terminale, testo e JSON. Se la
risoluzione fallisce, il precheck rimane bloccante.

Per errori `missing requires`, il riepilogo estrae la capability mancante e
propone ricerche read-only, ad esempio:

```bash
rpm -q --whatprovides "MFEcma(x86-64)"
yum provides "MFEcma(x86-64)"
```

SteamRoller non installa, rimuove o ripara pacchetti vendor durante il precheck.

Su host RHEL 8 installare `yum-utils` per fornire il plugin usato per il
suggerimento di reboot:

```bash
dnf install -y yum-utils
```

Se il plugin non è disponibile viene generato un warning. Il post-update
confronta inoltre il kernel attivo con quello più recente installato.

Livelli del risultato:

```text
PASS       tutti i controlli bloccanti sono superati
WARNING    si può procedere dopo la valutazione dell'operatore
FAIL       esiste almeno una condizione bloccante
```

Alias equivalenti per la modalità quiet:

```text
-q
--quiet
```

## 10. Precheck con quarantena repository

```bash
steamroller precheck ORION-LAB \
  --repo-off \
  -q \
  -sk foreman
```

Questa opzione modifica esplicitamente l'host gestito. Per ogni file `.repo`
non autorizzato:

1. crea un backup locale protetto;
2. crea `/etc/yum.repos.d/SteamRoller-RepoOff/RUN_ID/`;
3. sposta il file nella directory remota;
4. esegue il precheck completo sulla configurazione risultante;
5. mostra ogni file spostato.

## 11. Quarantena repository senza precheck

```bash
steamroller repo-off ORION-LAB -q -sk foreman
```

Esegue solamente backup e quarantena espliciti. Non avvia il precheck completo.

## 12. Reboot controllato e sequenziale

Esecuzione interattiva:

```bash
steamroller reboot ORION-LAB \
  --host velora-db-a01.ops.example \
  --host velora-db-a02.ops.example \
  -sk foreman
```

Ogni hostname deve corrispondere esattamente a un alias dell'inventario.
SteamRoller mostra l'elenco ordinato e richiede di digitare:

```text
REBOOT velora-db-a01.ops.example velora-db-a02.ops.example
```

L'esecuzione non interattiva richiede un'autorizzazione esplicita:

```bash
steamroller reboot ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --confirm \
  -q
```

Per cambiare il timeout predefinito di 900 secondi:

```bash
steamroller reboot ORION-LAB \
  --host velora-db-a01.ops.example \
  --timeout 1200 \
  -sk foreman
```

Comportamento di sicurezza:

- accetta uno o più host indicati esplicitamente;
- ogni host richiede una propria opzione `--host`;
- gli host sono gestiti in sequenza con Ansible `serial: 1`;
- processi `dnf`, `yum` o `rpm` attivi bloccano il reboot;
- mount fstab obbligatori mancanti bloccano il reboot;
- salva evidenze PRE prima della modifica;
- verifica ritorno SSH e variazione del boot ID;
- dopo il reboot controlla mount, kernel, uptime e unit fallite;
- nuove unit fallite producono un risultato FAIL.

Nella versione 0.3.5 non esiste l'opzione `--all`: SteamRoller non estende mai
implicitamente il comando all'intero inventario.

## 13. Aggiornamento DNF interattivo di un singolo host

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman
```

Ambiente e host sono disponibili tramite completamento Bash. Update accetta
un solo host esatto dell'inventario e richiede un terminale interattivo reale.
Non supporta `-q`, `--quiet` o conferme automatiche.

SteamRoller esegue prima il precheck completo sull'host selezionato. Un
risultato FAIL interrompe l'operazione; PASS e WARNING valutati possono
proseguire. DNF mostra quindi la transazione normale e domanda:

```text
Is this ok [y/N]:
```

Rispondere `y` per autorizzare le modifiche, oppure Invio/`n` per annullare.
Al termine SteamRoller registra transazione, history DNF, aggiornamenti
rimanenti, kernel, necessità di reboot, consistenza dei pacchetti e nuove unit
systemd fallite. Non riavvia mai automaticamente. Il report finale mostra il
comando completo e interattivo per il reboot dell'host aggiornato.

### Forzare errori di policy già valutati

Eseguire prima l'update normale. Se il precheck si ferma su un falso positivo
già valutato, ripetere con `-F`, `--force` o `--Force`:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  -F
```

SteamRoller riesegue il precheck, separa le condizioni forzabili dai blocchi
rigidi e mostra tutto ciò che verrebbe ignorato. Se non esistono blocchi rigidi
richiede la conferma esatta:

```text
FORCE UPDATE velora-db-a01.ops.example
```

La conferma DNF `[y/N]` rimane obbligatoria. Il report viene marcato `FORCED`,
elenca ogni condizione ignorata e non può avere un risultato migliore di
WARNING.

Tra le condizioni normalmente forzabili: policy repository personalizzati,
valori Satellite attesi non corrispondenti, raccolta inventario PostgreSQL e
mount fstab obbligatorio rilevato read-only. Un mount obbligatorio mancante non
è mai forzabile. Rimane bloccante anche un filesystem critico read-only tra
`/`, `/boot`, `/boot/efi`, `/var`, `/var/log` e `/tmp`.

Altri blocchi rigidi: spazio o inode insufficienti, sistema operativo non
supportato, raccolte obbligatorie fallite, repository richiesti non
disponibili, query aggiornamenti fallita o processi `dnf`, `yum`, `rpm` attivi.

### Accettare un errore `dnf check` preesistente e noto

Non usare il force generico per la salute delle dipendenze. Se `dnf check`
mostra una dipendenza vendor già nota ma `dnf update --assumeno` risolve una
transazione valida, usare l'eccezione dedicata:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --allow-dnf-check-failure
```

SteamRoller riesegue `dnf check`, conserva ogni finding, esegue
`LC_ALL=C dnf update --assumeno` e scrive `dnf-update-assumeno.txt`. Una
simulazione fallita interrompe l'operazione. Una simulazione positiva richiede:

```text
ALLOW DNF CHECK velora-db-a01.ops.example
```

Il vero `dnf update` rimane interattivo. Il report viene marcato
`DNF_CHECK_EXCEPTION` e non può terminare in PASS. Un finding accettato e
invariato rimane un warning; un nuovo problema di dipendenza è un errore.

### Proteggere una unit systemd PostgreSQL personalizzata

Alcuni sistemi legacy contengono modifiche locali direttamente in:

```text
/usr/lib/systemd/system/postgresql.service
```

Per salvare la unit e segnalare le modifiche senza ripristinarla:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --preserve-postgresql-unit backup
```

Per ripristinare esplicitamente una unit identificata da RPM come modificata:

```bash
steamroller update ORION-LAB \
  --host velora-db-a01.ops.example \
  -sk foreman \
  --preserve-postgresql-unit restore
```

Entrambe le modalità creano evidenze locali e remote protette, acquisiscono
`systemctl cat`, registrano l'RPM proprietario, calcolano checksum e producono
un diff unificato. `restore` esegue `systemctl daemon-reload` e
`systemd-analyze verify` dopo il ripristino. PostgreSQL non viene riavviato.

Il completamento Tab propone le modalità:

```bash
steamroller update ORION-LAB --host velora-db-a01.ops.example \
  --preserve-postgresql-unit <TAB><TAB>
```

```text
backup  restore
```

Il backup remoto, con permessi `0600`, viene salvato in:

```text
/var/lib/steamroller/backups/postgresql-unit/RUN_ID/postgresql.service
```

Il report locale può contenere:

```text
postgresql-unit-before.service
postgresql-unit-before.txt
postgresql-unit-after-update.service
postgresql-unit-after-update.txt
postgresql-unit-restored.service
postgresql-unit-restored.txt
postgresql-unit.diff
```

I file `restored` vengono creati solamente se il ripristino è necessario e ha
successo. Se DNF viene annullato, il backup rimane disponibile ma non viene
eseguito un ripristino inutile. Errori di copia, checksum, reload systemd o
validazione producono FAIL.

Il ripristino completo della unit vendor è una misura di compatibilità. La
soluzione permanente consigliata è spostare le direttive locali in:

```text
/etc/systemd/system/postgresql.service.d/override.conf
```

## 14. Stato dei report

```bash
steamroller status
```

Elenca tutti i report presenti sul control node. Per un solo host:

```bash
steamroller status --host db-a01.ops.example
```

Il completamento degli hostname deriva dalle directory dei report:

```bash
steamroller status --host <TAB><TAB>
```

La tabella mostra server, ora locale di esecuzione, RUN ID UTC e tipo di
operazione. I tipi includono `CONNECTIVITY`, `PRECHECK`, `REPO-OFF`, `REBOOT`,
`DNF-UPDATE` e le esecuzioni incomplete.

Con i sorgenti, i report sono salvati in:

```text
reports/SERVER_NAME/RUN_ID/
```

### Confrontare due report precheck espliciti

Host ed entrambi i RUN ID sono obbligatori:

```bash
steamroller diff --host db-a01.ops.example \
  --from 20261218T090000Z \
  --to 20261219T090000Z
```

SteamRoller non seleziona automaticamente le ultime esecuzioni. Verifica che i
RUN ID siano differenti, esistano sotto l'host selezionato, contengano
`precheck.txt` e abbiano file `summary.json` leggibili. Il confronto è locale e
non contatta l'host gestito.

Il risultato mostra sempre `FROM RUN ID` e `TO RUN ID`. Confronta lo stato
operativo strutturato escludendo RUN ID, timestamp, durata, comando di reboot
suggerito e percorsi specifici dell'esecuzione.

Completamento disponibile per host e RUN ID PRECHECK:

```bash
steamroller diff --host <TAB><TAB>
steamroller diff --host db-a01.ops.example --from <TAB><TAB>
```

## 15. Valori Satellite attesi per ambiente

Creare una configurazione facoltativa dell'ambiente:

```bash
cp inventories/dev/steamroller.yml.example \
   inventories/ORION-LAB/steamroller.yml
```

Esempio:

```yaml
---
steamroller_registration_mode: auto
steamroller_expected_satellite_server: astrion-sat-a01.ops.example
steamroller_expected_consumer_name: ""
steamroller_expected_organization: ExampleOrg
steamroller_expected_lifecycle_environment: Testing
steamroller_expected_content_view: Red_Hat_9_8
steamroller_required_repositories:
  - rhel-9-for-x86_64-baseos-rpms
  - rhel-9-for-x86_64-appstream-rpms
```

Per RHEL 8 utilizzare i repository corrispondenti:

```yaml
steamroller_required_repositories:
  - rhel-8-for-x86_64-baseos-rpms
  - rhel-8-for-x86_64-appstream-rpms
```

Gli ID dei repository custom Satellite possono variare. Copiare sempre i
valori esatti mostrati da `subscription-manager repos --list-enabled`.

Un consumer name atteso vuoto fa sì che ogni consumer Satellite rilevato venga
confrontato automaticamente con il FQDN del relativo host. Entrambi i valori e
la modalità di validazione rimangono visibili nel report.

## 16. Diagnostica Satellite standalone

Da eseguire direttamente sull'host gestito:

```bash
sudo ./scripts/test_satellite_check.sh
```

È una diagnostica mirata. Il normale workflow remoto rimane
`steamroller precheck`.

## 17. Comportamento dei codici di uscita

- `0`: operazione richiesta e risultato della flotta completati con successo;
- diverso da zero: configurazione locale non valida, host irraggiungibile,
  controllo fallito, reboot o update annullato, errore Ansible oppure
  validazione post-operazione fallita.

Prima di proseguire con la manutenzione, controllare sempre il riepilogo finale
e la directory del report indicata.
