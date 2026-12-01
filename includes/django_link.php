<?php
$django_url = 'http://localhost:8000';
$shared_secret = 'f8e3a784236aa6f0870d235b32e6a190e3f4c01de9d2aa36bed651255b46020e';

function base64url_encode($text)
{
    return rtrim(strtr(base64_encode($text), '+/', '-_'), '=');
}

function make_token($user_id, $secret)
{
    $data = json_encode([
        'uid' => (int) $user_id,
        'exp' => time() + 60,
        'jti' => bin2hex(random_bytes(16)),
    ]);
    $payload = base64url_encode($data);
    $signature = hash_hmac('sha256', $payload, $secret);
    return $payload . '.' . $signature;
}
