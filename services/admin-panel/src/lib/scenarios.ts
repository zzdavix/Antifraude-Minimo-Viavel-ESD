import { sendEvent, type ScoreResult } from '../api/scoringClient'

export interface ScenarioStep {
  playerId: string
  label: string
  result: ScoreResult
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

const BOT_FINGERPRINT_POOL = Array.from({ length: 5 }, (_, i) => `fp_bot_farm_${String(i + 1).padStart(2, '0')}`)

export async function* runBotScenario(playerId = 'bot_player_01'): AsyncGenerator<ScenarioStep> {
  for (let i = 1; i <= 12; i++) {
    const result = await sendEvent(playerId, 'BET_PLACED', {
      device_fingerprint: BOT_FINGERPRINT_POOL[i % BOT_FINGERPRINT_POOL.length],
      amount: 10.0,
      session_id: 's1',
    })
    yield { playerId, label: `Bot [${String(i).padStart(2, '0')}]`, result }
    if (result.quarantine_triggered) break
    await sleep(200)
  }
}

const MULTI_ACCOUNT_SHARED_FINGERPRINT = 'fp_shared_device_01'
const MULTI_ACCOUNT_SHARED_IP = '203.0.113.50'

export async function* runMultiAccountScenario(): AsyncGenerator<ScenarioStep> {
  for (let i = 1; i <= 5; i++) {
    const playerId = `multiacc_player_${String(i).padStart(2, '0')}`
    const result = await sendEvent(playerId, 'LOGIN', {
      device_fingerprint: MULTI_ACCOUNT_SHARED_FINGERPRINT,
      ip: MULTI_ACCOUNT_SHARED_IP,
    })
    yield { playerId, label: 'Multi-conta', result }
  }
}

const COLLUSION_SHARED_IP = '198.51.100.20'
const COLLUSION_AMOUNT = 25.0
const COLLUSION_DEVICE_POOL = ['fp_ring_device_01', 'fp_ring_device_02', 'fp_ring_device_03']

export async function* runCollusionScenario(): AsyncGenerator<ScenarioStep> {
  const players = Array.from({ length: 5 }, (_, i) => `collusion_player_${String(i + 1).padStart(2, '0')}`)
  for (let round = 1; round <= 6; round++) {
    for (let playerIndex = 0; playerIndex < players.length; playerIndex++) {
      const playerId = players[playerIndex]
      const fingerprint = COLLUSION_DEVICE_POOL[(round + playerIndex) % COLLUSION_DEVICE_POOL.length]
      const result = await sendEvent(playerId, 'BET_PLACED', {
        device_fingerprint: fingerprint,
        ip: COLLUSION_SHARED_IP,
        amount: COLLUSION_AMOUNT,
      })
      yield { playerId, label: `Conluio [rodada ${round}]`, result }
      if (result.quarantine_triggered) return
    }
  }
}

export async function* runMultiDeviceScenario(playerId = 'multidevice_player_01'): AsyncGenerator<ScenarioStep> {
  for (let i = 1; i <= 12; i++) {
    const result = await sendEvent(playerId, 'BET_PLACED', {
      device_fingerprint: `fp_device_${String(i).padStart(2, '0')}`,
      amount: 15.0,
    })
    yield { playerId, label: `Multi-dispositivo [${String(i).padStart(2, '0')}]`, result }
    if (result.quarantine_triggered) break
  }
}
