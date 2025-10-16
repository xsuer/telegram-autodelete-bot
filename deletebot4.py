import asyncio
from telethon import TelegramClient, events
from telethon.tl.types import Chat, Channel
import logging
import sys
import gc

# Logging minimalista - solo errori critici
logging.basicConfig(
    format='%(levelname)s: %(message)s',
    level=logging.WARNING,  # Solo warning ed errori
    stream=sys.stdout
)
logger = logging.getLogger(__name__)

# ===== CONFIGURAZIONE =====
API_ID = 23066529
API_HASH = '98bd1d61065a4801a064c7ade80d06b7'
PHONE = '+27797546015'
DELETE_AFTER_HOURS = 2

# Dizionario in-memory per scheduled deletions (invece di task multipli)
pending_deletions = {}

# Client ultra-leggero
client = TelegramClient(
    'autodelete',
    API_ID,
    API_HASH,
    connection_retries=2,
    retry_delay=1,
    auto_reconnect=True,
    sequential_updates=True,
    # Configurazioni per ridurre memoria
    flood_sleep_threshold=0,  # No sleep on flood
    request_retries=1,
    timeout=10
)


async def deletion_loop():
    """Loop unico che gestisce tutte le cancellazioni programmate"""
    while True:
        await asyncio.sleep(60)  # Check ogni minuto
        
        current_time = asyncio.get_event_loop().time()
        to_delete = []
        
        # Trova messaggi da cancellare
        for key, delete_time in list(pending_deletions.items()):
            if current_time >= delete_time:
                to_delete.append(key)
        
        # Cancella messaggi
        for key in to_delete:
            chat_id, msg_id = key
            try:
                await client.delete_messages(chat_id, msg_id)
                del pending_deletions[key]
            except:
                del pending_deletions[key]  # Rimuovi comunque
        
        # Garbage collection ogni 10 cicli
        if len(to_delete) > 0:
            gc.collect()


@client.on(events.NewMessage(outgoing=True))
async def handler_outgoing(event):
    """Handler messaggi in uscita - solo gruppi"""
    try:
        if isinstance(event.chat, (Chat, Channel)):
            # Calcola tempo di cancellazione
            delete_time = asyncio.get_event_loop().time() + (DELETE_AFTER_HOURS * 3600)
            pending_deletions[(event.chat_id, event.message.id)] = delete_time
    except:
        pass  # Ignora errori silenziosamente


@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def handler_incoming(event):
    """Handler messaggi privati - risposta 'oi'"""
    try:
        # Controlla solo ultimo messaggio (limit=1)
        msgs = await client.get_messages(event.chat_id, limit=1)
        
        # Se non è outgoing, rispondi
        if msgs and not msgs[0].out:
            await event.respond("oi")
    except:
        pass  # Ignora errori


async def main():
    """Funzione principale"""
    try:
        await client.start(phone=PHONE, max_attempts=2)
        
        # Avvia loop di cancellazione
        asyncio.create_task(deletion_loop())
        
        print("Bot attivo")
        
        # Garbage collection iniziale
        gc.collect()
        
        await client.run_until_disconnected()
        
    except Exception as e:
        logger.error(f"Errore: {e}")
        raise


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Stop")
    except Exception as e:
        logger.error(f"Crash: {e}")
        sys.exit(1)
