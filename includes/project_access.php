<?php
function can_access_project($pdo, $user_id, $project_id)
{
    if ($_SESSION['role'] == 'admin') {
        return true;
    }

    $stmt = $pdo->prepare('SELECT user_id FROM project_members WHERE project_id = ? AND user_id = ?');
    $stmt->execute([$project_id, $user_id]);

    if ($stmt->fetch()) {
        return true;
    }

    return false;
}

function is_valid_date($date)
{
    $parts = explode('-', $date);

    if (count($parts) != 3) {
        return false;
    }

    return checkdate((int) $parts[1], (int) $parts[2], (int) $parts[0]);
}
