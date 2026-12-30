# 🎤 Karaoke AI

![Karaoke screen: the lyrics light up word by word while a new song joins the queue](docs/karaoke.gif)

*Demo with a traditional Brazilian song and illustrative images. Song preparation is sped up. / Demonstração com uma cantiga popular e imagens ilustrativas. O preparo da música foi acelerado.*

**[English](#english)** · **[Português](#português)**

---

## English

A karaoke that runs on your own PC. You search for a song, and it downloads the video, turns the singer's voice down and shows lyrics that light up word by word.

- **Voice at 10%**, with the instruments at normal volume. You can change it during the song.
- **Queue** that prepares the next songs while one is playing and moves on by itself.
- **Phones:** guests scan a QR code and add songs to the queue.
- **Library:** each song is prepared only once. After that, it opens right away.

The app's screens are in Portuguese. This guide shows each button's name with its meaning.

### Install (first time only)

You don't need to know how to program: just copy and paste. You will need:

- A PC with 64-bit Windows 10 or 11
- About 6 GB of free disk space, plus room for the songs
- A good internet connection, because there are a few GB to download

#### 1. Download the karaoke

1. [Download the ZIP file](https://github.com/pauladis/karaoke-AI/archive/refs/heads/main.zip).
2. Right-click it and choose **Extract All**.
3. Open the extracted folder until you find one called `karaoke-AI-main` with the file `requirements.txt` inside.
4. Move that folder to the `C:` drive and rename it to `karaoke`.

In the end, the path should be `C:\karaoke`, with `requirements.txt` directly inside.

#### 2. Install the required programs

Open the Start menu, type **PowerShell** and press Enter. A text window will open. Copy each line below, paste it into the window with the right mouse button and press Enter. Wait for one to finish before pasting the next and, if Windows asks for permission, click **Yes**.

```powershell
winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
```

```powershell
winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
```

```powershell
winget install -e --id Microsoft.VCRedist.2015+.x64 --accept-source-agreements --accept-package-agreements
```

If it says a program is already installed, that's fine, just carry on.

**Now close the PowerShell window and open another one.** Otherwise, Windows won't find the new programs.

#### 3. Prepare the karaoke

In the new window, paste one line at a time:

```powershell
cd C:\karaoke
```

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The last one takes several minutes and may look stuck. It is done when the line `PS C:\karaoke>` appears again.

#### 4. Allow the TV and phones (optional)

If you will only use the PC, skip this step. In the same window, paste the line below and click **Yes** when Windows asks for permission:

```powershell
Start-Process powershell -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PWD\configurar-rede.ps1`""
```

This lets the karaoke through the firewall, only for your network, and creates the address `localhost.karaoke` on the PC.

### Start the karaoke

Do this every time you want to use it:

1. Open **PowerShell** from the Start menu.
2. Paste these lines, one at a time:

```powershell
cd C:\karaoke
```

```powershell
.venv\Scripts\python.exe -m app.main
```

3. When `Uvicorn running` appears, open your browser at **http://localhost**.

**Keep the PowerShell window open** while you use the karaoke. To turn it off, close the window.

If Windows asks about the firewall, click **Allow**.

### Sing

1. Type the artist and song and click **Buscar** (search).
2. Click **Pôr na fila** (add to queue) on the video you want.
3. Wait for the song to be ready. The **Fila** (queue) tab shows its progress.
4. Click **Tocar** (play). From then on, the queue moves by itself.

Each new song takes a few minutes: about 3 on a fast PC, and longer on a basic one. The very first song takes longer, because the karaoke downloads over 1 GB of artificial intelligence files.

#### At a party, with a TV and phones

The PC, TV and phones must be on the same Wi-Fi, and step 4 of the installation must have been done.

1. In the TV's browser, open **http://karaoke.local** and click **Tocar** (play) once.
2. Guests point their phone camera at the QR code on the screen. There they can search for songs, add them to the queue and, if they like, give their name.

Have some songs ready before people arrive. There is no password: anyone who opens the TV's address on a phone can also skip and delete songs.

#### Adjustments

- **Lyrics too early or too late:** change the number in **Letra** (lyrics), below the video. Positive delays them, negative brings them forward.
- **Wrong or missing lyrics:** in the **Biblioteca** (library) tab, use **Buscar letra** (search lyrics), **Colar letra** (paste lyrics) or **Trocar letra** (replace lyrics).
- **Free up space:** in **Biblioteca**, use **Apagar** (delete) on a song or **Limpar biblioteca** (clear library) to delete them all.

### Take your songs to another PC

Finished songs are kept in `C:\karaoke\data`. With the karaoke turned off, copy that folder into the `karaoke` folder on the other PC.

### If something goes wrong

| What happens | What to do |
| --- | --- |
| `winget` is not recognized | Update **App Installer** in the Microsoft Store and open PowerShell again |
| `py` is not recognized | Close PowerShell and open another one. If it continues, restart the PC |
| `requirements.txt` and "No such file" appear | The folder is in the wrong place. Check that `C:\karaoke\requirements.txt` exists |
| The browser doesn't open the page | Check that the PowerShell window is still open and type the address with `http://` |
| An error with `address` and `port 80` when starting | The karaoke is already running in another window, or another program is using port 80 |
| The TV or phone doesn't open `karaoke.local` | Some devices don't accept that name. Use the QR code or, on the TV, the number address explained below |
| Songs no longer download | YouTube has probably changed. Turn the karaoke off and run the update command below |

**Number address:** run `ipconfig` in PowerShell and look for **IPv4 Address**, something like `192.168.0.10`. On the TV, open `http://` followed by that number.

**Update the program that downloads the songs:** in PowerShell, after `cd C:\karaoke`:

```powershell
.venv\Scripts\python.exe -m pip install -U yt-dlp
```

### Limitations

- The focus is Portuguese and English. Japanese lyrics are written the way a Brazilian would read them; other languages may look odd.
- Voice separation is not perfect, and a little of the voice may remain.
- Videos longer than 15 minutes are not accepted.

### System design

![Diagram: phones add songs to the server on your PC, which downloads, splits the voice, finds and times the lyrics, and the TV plays the result](docs/system-design-en.svg)

### For programmers

`yt-dlp` downloads the video, [Demucs](https://github.com/adefossez/demucs) separates the voice (on the CPU), [LRCLIB](https://lrclib.net) provides candidate lyrics, and torchaudio's `MMS_FA` model aligns each candidate with the isolated voice. The best match is used. In the browser, the audio is the clock, and the video and lyrics follow it.

| File | Contents |
| --- | --- |
| `app/main.py` | Server, queue and library |
| `app/pipeline.py` | Download and voice separation |
| `app/lyrics.py` | Lyrics search and alignment |
| `app/japanese.py` | Japanese lyrics in Brazilian spelling |
| `app/static/index.html` | Main screen (PC and TV) |
| `app/static/fila.html` | Phone page |
| `tests/` | Automated tests |
| `data/` | Songs and queue (not in git) |

To run the tests, which take a few seconds and need no internet:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

```powershell
.venv\Scripts\python.exe -m pytest
```

Add `--local` to the end of the start command to allow access only from the PC itself.

### Legal notice

For personal use. Downloading videos from YouTube goes against its terms of service, and songs and lyrics are protected by copyright. Do not distribute the files the karaoke creates.

Code under the [Apache 2.0 license](LICENSE).

---

## Português

Um karaokê que roda no seu próprio PC. Você busca a música, e ele baixa o clipe, abaixa a voz do cantor e mostra a letra acendendo palavra por palavra.

- **Voz a 10%**, com os instrumentos no volume normal. Dá para mudar durante a música.
- **Fila** que prepara as próximas músicas enquanto uma toca e passa sozinha para a seguinte.
- **Celular:** os convidados leem um QR code e põem músicas na fila.
- **Biblioteca:** cada música é preparada uma vez só. Depois, abre na hora.

### Instalar (só na primeira vez)

Você não precisa saber programar: é copiar e colar. Você vai precisar de:

- Um PC com Windows 10 ou 11 de 64 bits
- Uns 6 GB livres no disco, mais o espaço das músicas
- Internet boa, porque são alguns GB para baixar

#### 1. Baixe o karaokê

1. [Baixe o arquivo ZIP](https://github.com/pauladis/karaoke-AI/archive/refs/heads/main.zip).
2. Clique nele com o botão direito e escolha **Extrair Tudo**.
3. Abra a pasta extraída até encontrar uma chamada `karaoke-AI-main` que tenha o arquivo `requirements.txt` dentro.
4. Mova essa pasta para o disco `C:` e mude o nome dela para `karaoke`.

No fim, o caminho deve ser `C:\karaoke`, com o `requirements.txt` logo dentro.

#### 2. Instale os programas necessários

Abra o menu Iniciar, digite **PowerShell** e aperte Enter. Vai abrir uma janela de texto. Copie cada linha abaixo, cole na janela com o botão direito do mouse e aperte Enter. Espere uma terminar antes de colar a próxima e, se o Windows pedir permissão, clique em **Sim**.

```powershell
winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
```

```powershell
winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
```

```powershell
winget install -e --id Microsoft.VCRedist.2015+.x64 --accept-source-agreements --accept-package-agreements
```

Se aparecer que o programa já está instalado, tudo bem, siga em frente.

**Agora feche a janela do PowerShell e abra outra.** Sem isso, o Windows não encontra os programas novos.

#### 3. Prepare o karaokê

Na janela nova, cole uma linha por vez:

```powershell
cd C:\karaoke
```

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

A última demora vários minutos e pode parecer parada. Ela terminou quando a linha `PS C:\karaoke>` aparecer de novo.

#### 4. Libere a TV e os celulares (opcional)

Se for usar só o PC, pule este passo. Na mesma janela, cole a linha abaixo e clique em **Sim** quando o Windows pedir permissão:

```powershell
Start-Process powershell -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PWD\configurar-rede.ps1`""
```

Isso libera o karaokê no firewall, só para a sua rede, e cria o endereço `localhost.karaoke` no PC.

### Ligar o karaokê

Faça isto toda vez que for usar:

1. Abra o **PowerShell** pelo menu Iniciar.
2. Cole estas linhas, uma por vez:

```powershell
cd C:\karaoke
```

```powershell
.venv\Scripts\python.exe -m app.main
```

3. Quando aparecer `Uvicorn running`, abra o navegador em **http://localhost**.

**Deixe a janela do PowerShell aberta** enquanto usa o karaokê. Para desligar, feche a janela.

Se o Windows perguntar sobre o firewall, clique em **Permitir**.

### Cantar

1. Digite o artista e a música e clique em **Buscar**.
2. Clique em **Pôr na fila** no clipe que quiser.
3. Espere a música ficar pronta. O andamento aparece na aba **Fila**.
4. Clique em **Tocar**. Daí em diante, a fila anda sozinha.

Cada música nova leva alguns minutos: uns 3 em um PC rápido, e mais em um PC simples. A primeira de todas demora mais, porque o karaokê baixa mais de 1 GB de arquivos de inteligência artificial.

#### Na festa, com TV e celulares

O PC, a TV e os celulares precisam estar no mesmo Wi-Fi, e o passo 4 da instalação precisa ter sido feito.

1. No navegador da TV, abra **http://karaoke.local** e clique em **Tocar** uma vez.
2. Os convidados apontam a câmera do celular para o QR code na tela. Lá eles buscam músicas, põem na fila e, se quiserem, dizem o nome.

Deixe algumas músicas prontas antes de o pessoal chegar. Não há senha: quem abrir o endereço da TV no celular também consegue pular e apagar músicas.

#### Ajustes

- **Letra adiantada ou atrasada:** mude o número em **Letra**, embaixo do clipe. Positivo atrasa, negativo adianta.
- **Letra errada ou faltando:** na aba **Biblioteca**, use **Buscar letra**, **Colar letra** ou **Trocar letra**.
- **Liberar espaço:** na **Biblioteca**, use **Apagar** em uma música ou **Limpar biblioteca** para apagar todas.

### Levar as músicas para outro PC

As músicas prontas ficam em `C:\karaoke\data`. Com o karaokê desligado, copie essa pasta para dentro da pasta `karaoke` do outro PC.

### Se algo der errado

| O que acontece | O que fazer |
| --- | --- |
| `winget` não é reconhecido | Atualize o **Instalador de Aplicativo** na Microsoft Store e abra o PowerShell de novo |
| `py` não é reconhecido | Feche o PowerShell e abra outro. Se continuar, reinicie o PC |
| Aparece `requirements.txt` e "No such file" | A pasta está no lugar errado. Confira se existe `C:\karaoke\requirements.txt` |
| O navegador não abre a página | Veja se a janela do PowerShell continua aberta e digite o endereço com `http://` |
| Erro com `address` e `port 80` ao ligar | O karaokê já está ligado em outra janela, ou outro programa está usando a porta 80 |
| A TV ou o celular não abre `karaoke.local` | Alguns aparelhos não aceitam esse nome. Use o QR code ou, na TV, o endereço de números explicado abaixo |
| As músicas não baixam mais | O YouTube deve ter mudado. Desligue o karaokê e rode o comando de atualização abaixo |

**Endereço de números:** rode `ipconfig` no PowerShell e procure **Endereço IPv4**, algo como `192.168.0.10`. Na TV, abra `http://` seguido desse número.

**Atualizar o programa que baixa as músicas:** no PowerShell, depois de `cd C:\karaoke`:

```powershell
.venv\Scripts\python.exe -m pip install -U yt-dlp
```

### Limitações

- O foco é português e inglês. Letras em japonês aparecem escritas do jeito que um brasileiro lê; outros idiomas podem sair estranhos.
- A separação da voz não é perfeita, e pode sobrar um pouco dela.
- Vídeos de mais de 15 minutos não são aceitos.

### Desenho do sistema

![Diagrama: os celulares põem músicas no servidor do seu PC, que baixa, separa a voz, acha a letra e acerta o tempo, e a TV toca o resultado](docs/system-design-pt.svg)

### Para quem programa

O `yt-dlp` baixa o clipe, o [Demucs](https://github.com/adefossez/demucs) separa a voz (na CPU), o [LRCLIB](https://lrclib.net) fornece as letras candidatas e o modelo `MMS_FA`, do torchaudio, alinha cada uma com a voz isolada. A que melhor combina é usada. No navegador, o áudio é o relógio, e o vídeo e a letra o seguem.

| Arquivo | Conteúdo |
| --- | --- |
| `app/main.py` | Servidor, fila e biblioteca |
| `app/pipeline.py` | Download e separação da voz |
| `app/lyrics.py` | Busca e alinhamento das letras |
| `app/japanese.py` | Letra japonesa com grafia brasileira |
| `app/static/index.html` | Tela principal (PC e TV) |
| `app/static/fila.html` | Página dos celulares |
| `tests/` | Testes automáticos |
| `data/` | Músicas e fila (fora do git) |

Para rodar os testes, que levam alguns segundos e não usam internet:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

```powershell
.venv\Scripts\python.exe -m pytest
```

Com `--local` no fim do comando de ligar, só o próprio PC consegue acessar.

### Aviso legal

Para uso pessoal. Baixar vídeos do YouTube contraria os termos de serviço deles, e músicas e letras têm direitos autorais. Não distribua os arquivos que o karaokê cria.

Código sob a [licença Apache 2.0](LICENSE).
