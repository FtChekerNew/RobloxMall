--!strict
-- Endless night anomalies (nights 16+). Nights 1..15 stay completely untouched.
export type Anomaly = {
	id: string,
	title: string,
	hint: string,
	speedMult: number,
	shutterDamage: number,
	pulseBonus: number,
	atmoDensity: number,
	exposure: number,
}
local POOL: { Anomaly } = {
	{
		id = "blackout",
		title = "Сбой сети",
		hint = "Сбой сети · угрозы быстрее, темнота глубже",
		speedMult = 1.15,
		shutterDamage = 25,
		pulseBonus = 0,
		atmoDensity = 0.46,
		exposure = -0.58,
	},
	{
		id = "surge",
		title = "Скачок эфира",
		hint = "Скачок эфира · импульс действует +4 с",
		speedMult = 1.10,
		shutterDamage = 25,
		pulseBonus = 4,
		atmoDensity = 0.39,
		exposure = -0.30,
	},
	{
		id = "lockdown",
		title = "Ночной шум",
		hint = "Ночной шум · сильные удары по ставням",
		speedMult = 1.05,
		shutterDamage = 35,
		pulseBonus = 0,
		atmoDensity = 0.41,
		exposure = -0.38,
	},
	{
		id = "quiet_fog",
		title = "Мёртвая тишина",
		hint = "Мёртвая тишина · густой туман, угрозы медленнее",
		speedMult = 0.80,
		shutterDamage = 20,
		pulseBonus = 0,
		atmoDensity = 0.50,
		exposure = -0.32,
	},
}
local Events = {}
Events.pool = POOL
function Events.forNight(day: number, night: boolean, seed: number): Anomaly?
	if not night or day <= 15 then
		return nil
	end
	local rng = Random.new(seed + day * 97)
	local idx = rng:NextInteger(1, #POOL)
	return POOL[idx]
end
return Events
