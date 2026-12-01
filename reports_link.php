<?php
require_once __DIR__ . '/includes/auth_check.php';
require_once __DIR__ . '/includes/django_link.php';

$token = make_token($_SESSION['user_id'], $shared_secret);

header('Cache-Control: no-store');
header('Referrer-Policy: no-referrer');
header('Location: ' . $django_url . '/sso/?token=' . urlencode($token));
exit;
