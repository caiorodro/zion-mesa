try {
    $resp = Invoke-RestMethod -Uri 'http://127.0.0.1:2005/get_Lista_Produtos_Cardapio_Digital' -Method Get
    $data = if ($resp -is [System.Array] -and $resp.Count -gt 0 -and $resp[0].PSObject.Properties.Name -contains 'message') {
        $resp[0].message | ConvertFrom-Json
    } else {
        $resp
    }

    $products = $data | ForEach-Object {
        $f1 = [string]$_.FOTO_PRODUTO
        $f2 = [string]$_.FOTO_BASE64
        $f3 = [string]$_.FOTO
        $f4 = [string]$_.FOTO_URL
        
        $chosen = if(-not [string]::IsNullOrWhiteSpace($f1)){$f1}
                  elseif(-not [string]::IsNullOrWhiteSpace($f2)){$f2}
                  elseif(-not [string]::IsNullOrWhiteSpace($f3)){$f3}
                  else{$f4}

        [pscustomobject]@{
            id_produto = $_.ID_PRODUTO
            descricao = $_.DESCRICAO
            descricao_abreviada = $_.DESCRICAO_ABREVIADA
            preco = $_.PRECO_VENDA
            foto_url = $chosen
            id_tributo = $_.ID_TRIBUTO
            codigo_produto = $_.CODIGO_PRODUTO
        }
    }

    $output = @{
        generated_at = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ssZ")
        products = $products
        optionals = @()
    }

    if (!(Test-Path "data")) { New-Item -ItemType Directory -Path "data" }
    $json = $output | ConvertTo-Json -Depth 10
    [System.IO.File]::WriteAllText("$PWD\data\produtos_cache.json", $json, [System.Text.Encoding]::UTF8)

    $total = $products.Count
    $com_foto = ($products | Where-Object { -not [string]::IsNullOrWhiteSpace($_.foto_url) }).Count
    $sem_foto = $total - $com_foto

    Write-Host "total_products: $total"
    Write-Host "com_foto: $com_foto"
    Write-Host "sem_foto: $sem_foto"
    Write-Host "--- Estrutura (Primeiras 10 linhas) ---"
    Get-Content "data\produtos_cache.json" | Select-Object -First 10
} catch {
    Write-Error $_.Exception.Message
}
