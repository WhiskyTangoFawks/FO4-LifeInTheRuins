Scriptname ASDAPI extends Quest

ActorValue Property IncomingDamageMultiplier Auto Const Mandatory
ActorValue Property OutgoingDamageMultiplier Auto Const Mandatory
String Property MCMPluginName = "AdjustableSurvivalModeDamage" AutoReadOnly Hidden
Float Property MinValue = 0.1 AutoReadOnly Hidden
Float Property MaxValue = 100 AutoReadOnly Hidden

Event OnInit()

	ModifyDamageMultiplierFromMCMSettings()

EndEvent

Function ModifyDamageMultiplierFromMCMSettings()

	Float mcmIncomingValue = GetMCMSetting(true)
	Float mcmOutgoingValue = GetMCMSetting(false)

	ModifyDamageMultiplier(true, mcmIncomingValue, true)
	ModifyDamageMultiplier(false, mcmOutgoingValue, true)

EndFunction

Function ModifyDamageMultiplier(Bool incoming, Float val, Bool overwriteMCMSetting)

	val = ValidateValue(val)

	ActorValue TargetMultiplier
	If(incoming)
		TargetMultiplier = IncomingDamageMultiplier
	Else
		TargetMultiplier = OutgoingDamageMultiplier
	EndIf

	Game.GetPlayer().SetValue(TargetMultiplier, val)

	If(overwriteMCMSetting)
		SetMCMSetting(incoming, val)
	EndIf

EndFunction

Float Function SetMCMSetting(Bool incoming, Float val)

	String settingName = GetMCMSettingName(incoming)
	MCM.SetModSettingFloat(MCMPluginName, settingName, val)

EndFunction

Float Function GetMCMSetting(Bool incoming) 

	String settingName = GetMCMSettingName(incoming)
	Float settingValue = MCM.GetModSettingFloat(MCMPluginName, settingName)

	Return settingValue

EndFunction

String Function GetMCMSettingName(Bool incoming)

	If(incoming)
		Return "fIncoming:Main"
	Else
		Return "fOutgoing:Main"
	EndIf

EndFunction

Float Function ValidateValue(Float val)

	If(val < MinValue)
		Return MinValue
	EndIf

	If(val > MaxValue)
		Return MaxValue
	EndIf

	Return val

EndFunction
