SELECT
    CASE
        WHEN p.PayMethod = 103 AND p.Id_Location = 24 THEN 'Parco'
        WHEN p.Id_Location = 1 THEN 'Entrada 1'
        WHEN p.Id_Location = 2 THEN 'Entrada 2'
        WHEN p.Id_Location = 3 THEN 'Entrada 3'
        WHEN p.Id_Location = 4 THEN 'Entrada 4'
        WHEN p.Id_Location = 5 THEN 'Entrada 5'
        WHEN p.Id_Location = 6 THEN 'Entrada 6'
        WHEN p.Id_Location = 7 THEN 'Entrada 7'
        WHEN p.Id_Location = 8 THEN 'Entrada 8'
        WHEN p.Id_Location = 9 THEN 'Entrada 9'
        WHEN p.Id_Location = 10 THEN 'Entrada 10'
        WHEN p.Id_Location = 11 THEN 'Entrada 11'
        WHEN p.Id_Location = 12 THEN 'Entrada 12'
        WHEN p.Id_Location = 13 THEN 'Salida 1'
        WHEN p.Id_Location = 14 THEN 'Salida 2'
        WHEN p.Id_Location = 15 THEN 'Salida 3'
        WHEN p.Id_Location = 16 THEN 'Salida 4'
        WHEN p.Id_Location = 17 THEN 'Salida 5'
        WHEN p.Id_Location = 18 THEN 'Salida 6'
        WHEN p.Id_Location = 19 THEN 'Salida 7'
        WHEN p.Id_Location = 20 THEN 'Salida 8'
        WHEN p.Id_Location = 21 THEN 'Salida 9'
        WHEN p.Id_Location = 22 THEN 'Salida 10'
        WHEN p.Id_Location = 23 THEN 'TPV'
        WHEN p.Id_Location = 24 THEN 'Cajero 1'
        WHEN p.Id_Location = 25 THEN 'Cajero 2'
        WHEN p.Id_Location = 26 THEN 'Cajero 3'
        WHEN p.Id_Location = 27 THEN 'Cajero 4'
        WHEN p.Id_Location = 28 THEN 'Cajero 5'
        WHEN p.Id_Location = 29 THEN 'Cajero 6'
        WHEN p.Id_Location = 30 THEN 'Cajero 7'
        WHEN p.Id_Location = 31 THEN 'Cajero 8'
        WHEN p.Id_Location = 32 THEN 'Cajero 9'
        WHEN p.Id_Location = 33 THEN 'Cajero 10'
        WHEN p.Id_Location = 34 THEN 'Cajero 11'
        WHEN p.Id_Location = 35 THEN 'Cajero 12'
        WHEN p.Id_Location = 36 THEN 'Cajero 13'
        WHEN p.Id_Location = 37 THEN 'Cajero 14'
        WHEN p.Id_Location = 38 THEN 'Cajero 15'
        WHEN p.Id_Location = 39 THEN 'Cajero 16'
        WHEN p.Id_Location = 40 THEN 'Cajero 17'
        WHEN p.Id_Location = 41 THEN 'Cajero 18'
        WHEN p.Id_Location = 42 THEN 'Cajero 19'
        WHEN p.Id_Location = 43 THEN 'Cajero 20'
        WHEN p.Id_Location = 44 THEN 'Cajero 21'
        WHEN p.Id_Location = 45 THEN 'Cajero 22'
        WHEN p.Id_Location = 46 THEN 'Cajero 23'
        WHEN p.Id_Location = 47 THEN 'Cajero 24'
        WHEN p.Id_Location = 53 THEN 'Entrada 13'
        ELSE 'Otro'
    END AS 'Equipo pago'
    ,(t.[TransactionDateStamp] + CAST(t.[TransactionTimeStamp] AS DATETIME)) AS 'Fecha y Hora Entrada'
    ,(CAST(p.[Date] AS DATETIME) + CAST(p.[Time] AS DATETIME)) AS 'Fecha y Hora Pago'
    ,p.[TicketNumber] AS 'Boleto'
    ,p.[Amount]/100 AS 'Monto'
    ,COALESCE(r.RebateAmount, 0) AS 'Monto Descuento'
    ,p.[AmountPaid]/100 AS 'Monto Pagado'
    ,CASE r.RebateType
        WHEN 1 THEN 'GUARDERIA'
        WHEN 2 THEN 'DEXFIT'
        WHEN 4 THEN 'Administracion'
        WHEN 5 THEN 'Hotel Aloft'
        WHEN 3 THEN 'Empleado'
        WHEN 6 THEN 'Casino'
        WHEN 7 THEN 'Kavak'
        WHEN 8 THEN 'Mercadito'
        WHEN 9 THEN 'Garage 290'
        WHEN 10 THEN 'Wework'
        WHEN 11 THEN 'Planet'
        WHEN 12 THEN 'Sin Costo'
    END AS Descuento
    ,p.[PreviousStationAddress] AS 'Equipo Previo'
FROM [Opms].[dbo].[Payments] p
INNER JOIN [Opms].[dbo].[Transactions] t
    ON p.TicketNumber = t.TicketNumber
    AND t.TransactionType = 20
OUTER APPLY (
    SELECT TOP 1
        r.RebateAmount AS RebateAmount,
        r.RebateType AS RebateType 
    FROM [Opms].[dbo].[Rebates] r
    WHERE r.TicketId = p.TicketNumber
      AND r.[Date] >= DATEADD(DAY, -2, CAST(GETDATE() AS DATE))
      ORDER BY r.Date, r.Time
) r 
WHERE p.[Date] >= DATEADD(DAY, -1, CAST(GETDATE() AS DATE))
ORDER BY p.Date DESC, p.Time DESC;