-- ============================================================
--  Reporte: Acciones de barreras
--
--  La app inyecta DOS parametros, en este orden:
--      1) Fecha y hora de INICIO   -> @FechaInicio
--      2) Fecha y hora de FIN      -> @FechaFin
--  (los marcadores de parametro son los signos de interrogacion
--   que aparecen en los DECLARE de abajo; no agregues mas)
--
--  Nota: se usa el nombre completo [janus].[janus].[action_performed]
--  (3 partes), por lo que no hace falta un "USE janus".
-- ============================================================

DECLARE @FechaInicio DATETIME = ?;
DECLARE @FechaFin    DATETIME = ?;

SELECT
   -- action_performed_id,
    name AS Accion,
    reason as Razón,
    status as Estatus,
    --virtual_parking_id,
   case  virtual_parking_id

            WHEN 4 THEN 'E1'
            WHEN 5 THEN 'E2'
            WHEN 6 THEN 'E3'
            WHEN 7 THEN 'E4'
            WHEN 8 THEN 'E5'
            WHEN 9 THEN 'E6'
            WHEN 10 THEN 'E7'
            WHEN 11 THEN 'E8'
            WHEN 12 THEN 'E9'
            WHEN 13 THEN 'E10'
            WHEN 14 THEN 'E11'
            WHEN 15 THEN 'E12'

            WHEN 16 THEN 'S1'
            WHEN 17 THEN 'S2'
            WHEN 18 THEN 'S3'
            WHEN 19 THEN 'S4'
            WHEN 20 THEN 'S5'
            WHEN 21 THEN 'S6'
            WHEN 22 THEN 'S7'
            WHEN 23 THEN 'S8'
            WHEN 24 THEN 'S9'
            WHEN 25 THEN 'S10'
            ELSE 'Otro'

   end as Equipo,
    DATEADD(HOUR, -6, DATEADD(SECOND, [timestamp]/1000, '1970-01-01')) AS Fecha,
    user_id as Usuario
FROM [janus].[janus].[action_performed]
WHERE [timestamp] BETWEEN
      DATEDIFF_BIG(MILLISECOND, '1970-01-01', DATEADD(HOUR, 6, @FechaInicio))
  AND DATEDIFF_BIG(MILLISECOND, '1970-01-01', DATEADD(HOUR, 6, @FechaFin))
ORDER BY [timestamp] DESC;