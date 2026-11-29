-- Minimal mGBA Lua QA driver: boot, log state, advance frames with A, screenshot.
local frame = 0
local shots = 0

local function log(msg)
  console:log("[QA] " .. tostring(msg))
end

log("script loaded")

callbacks:add("frame", function()
  frame = frame + 1
  if frame == 60 then
    log("booted frame 60")
  end
  if frame % 30 == 0 and frame <= 600 then
    -- hold A briefly (key 0 = A in mGBA Lua)
    emu:setKeys(1)
  elseif frame % 30 == 3 and frame <= 600 then
    emu:setKeys(0)
  end
  if frame == 120 or frame == 300 or frame == 600 then
    shots = shots + 1
    local ok, err = pcall(function() emu:screenshot("/sandbox/build/qa_docker_" .. shots .. ".png") end)
    log("screenshot " .. shots .. " ok=" .. tostring(ok) .. " err=" .. tostring(err))
  end
  if frame > 700 then
    log("QA done")
    emu:stop()
  end
end)
