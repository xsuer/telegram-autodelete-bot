import asyncio
from telethon import TelegramClient, events
from telethon.tl.types import Chat, Channel
import logging
import sys

# Configurazione logging minimalista
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    stream=sys.stdout
)
logger = logging.getLogger(__name__)

# ===== CONFIGURAZIONE =====
API_ID = 23066529
API_HASH = '98bd1d61065a4801a064c7ade80d06b7'
PHONE = '+27797546015'
DELETE_AFTER_HOURS = 2

# Client con configurazioni ottimizzate per basso consumo di memoria
client = TelegramClient(
    'autodelete',
    API_ID,
    API_HASH,
    connection_retries=3,
    retry_delay=1,
    auto_reconnect=True,
    sequential_updates=True  # Processa gli update uno alla volta
)


async def schedule_message_deletion(chat_id, message_id, delay_hours):
    """Programma la cancellazione di un messaggio dopo X ore"""
    await asyncio.sleep(delay_hours * 3600)
    
    try:
        await client.delete_messages(chat_id, message_id)
        logger.info(f"🗑️ Messaggio {message_id} cancellato dopo {delay_hours}h")
    except Exception as e:
        logger.warning(f"⚠️ Errore cancellazione msg {message_id}: {e}")


@client.on(events.NewMessage(outgoing=True))
async def handler_outgoing(event):
    """Handler messaggi in uscita - solo per gruppi"""
    try:
        # Verifica se è un gruppo/canale (senza fare get_chat per risparmiare memoria)
        if isinstance(event.chat, (Chat, Channel)):
            logger.info(f"📤 Msg inviato, cancellazione tra {DELETE_AFTER_HOURS}h")
            # Crea task asincrono senza attendere
            asyncio.create_task(
                schedule_message_deletion(event.chat_id, event.message.id, DELETE_AFTER_HOURS)
            )
    except Exception as e:
        logger.error(f"❌ Errore handler outgoing: {e}")


@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def handler_incoming(event):
    """Handler messaggi privati in arrivo"""
    try:
        # Controlla solo gli ultimi 3 messaggi per risparmiare memoria
        msgs = await client.get_messages(event.chat_id, limit=3)
        
        # Se nessun messaggio è outgoing, è una nuova chat
        if not any(m.out for m in msgs):
            await event.respond("oi")
            logger.info(f"👋 Risposto 'oi' a {event.sender_id}")
    except Exception as e:
        logger.error(f"❌ Errore handler incoming: {e}")


async def main():
    """Funzione principale ottimizzata"""
    try:
        logger.info("🚀 Avvio userbot...")
        
        # Start con device_model e system_version custom per ridurre footprint
        await client.start(
            phone=PHONE,
            max_attempts=3
        )
        
        me = await client.get_me()
        logger.info(f"✅ Connesso come: {me.first_name}")
        logger.info(f"⏰ Auto-delete dopo {DELETE_AFTER_HOURS}h attivo")
        logger.info("💬 Risposta 'oi' attiva")
        logger.info("="*50)
        
        # Mantieni attivo
        await client.run_until_disconnected()
        
    except Exception as e:
        logger.error(f"❌ Errore fatale: {e}")
        raise


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Userbot fermato")
    except Exception as e:
        logger.error(f"💥 Crash: {e}")
        sys.exit(1)