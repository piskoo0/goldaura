document.addEventListener("DOMContentLoaded", function () {
  var uploadInput = document.getElementById("image_files");
  var previewImage = document.querySelector(".image-preview img");
  var uploadText = document.querySelector(".upload-box-text");
  var uploadError = document.querySelector(".upload-error");
  var removeButton = document.querySelector(".image-preview-remove");
  var hiddenImageInput = document.getElementById("image");
  var uploadBox = document.getElementById("upload_box");
  var imagePreview = document.getElementById("image_preview");
  var imageInfo = document.getElementById("image_info");
  var imgDimensions = document.getElementById("img_dimensions");
  var imgSize = document.getElementById("img_size");
  var imgWarnings = document.getElementById("img_warnings");
  var warningsList = document.getElementById("warnings_list");

  const RECOMMENDED_SIZE = 1500; // 1500x1500
  const MINIMUM_SIZE = 1000;    // 1000x1000
  const MAX_FILE_SIZE = 5 * 1024 * 1024; // 5 MB

  function resetPreview() {
    if (previewImage) {
      previewImage.src = "";
      previewImage.alt = "Aucune image sélectionnée";
      if (previewImage.parentElement) {
        previewImage.parentElement.classList.remove("has-image");
      }
    }
    if (imageInfo) {
      imageInfo.style.display = "none";
    }
    if (uploadText) {
      uploadText.textContent = "Glissez les images ici ou cliquez pour sélectionner";
    }
    if (hiddenImageInput) {
      hiddenImageInput.value = "";
    }
    if (uploadInput) {
      uploadInput.value = "";
    }
    if (uploadError) {
      uploadError.textContent = "";
    }
    if (uploadBox && imagePreview) {
      uploadBox.style.display = "block";
      imagePreview.style.display = "none";
    }
  }

  function showImageInfo(file, width, height) {
    if (!imageInfo || !imgDimensions || !imgSize || !warningsList || !imgWarnings) return;

    // Show dimensions
    imgDimensions.textContent = `${width} × ${height} px`;

    // Show file size
    var sizeMB = (file.size / (1024 * 1024)).toFixed(2);
    imgSize.textContent = `${sizeMB} MB`;

    // Check for warnings
    var warnings = [];

    if (file.size > MAX_FILE_SIZE) {
      warnings.push(`Fichier trop volumineux: ${sizeMB}MB (max: 5MB)`);
    }

    if (width < MINIMUM_SIZE || height < MINIMUM_SIZE) {
      warnings.push(
        `Image trop petite: ${width}×${height}px. ` +
        `Minimum requis: ${MINIMUM_SIZE}×${MINIMUM_SIZE}px`
      );
    } else if (width < RECOMMENDED_SIZE || height < RECOMMENDED_SIZE) {
      warnings.push(
        `Image plus petite que recommandée: ${width}×${height}px. ` +
        `Recommandé: ${RECOMMENDED_SIZE}×${RECOMMENDED_SIZE}px`
      );
    }

    if (Math.abs(width - height) > 50) {
      warnings.push(
        `Image non carrée: ${width}×${height}px. ` +
        `Les images carrées (1:1) s'affichent mieux`
      );
    }

    // Display warnings
    if (warnings.length > 0) {
      imgWarnings.style.display = "block";
      warningsList.innerHTML = "";
      warnings.forEach(function(warning) {
        var li = document.createElement("li");
        li.textContent = warning;
        warningsList.appendChild(li);
      });
    } else {
      imgWarnings.style.display = "none";
    }

    imageInfo.style.display = "block";
  }

  function showPreview(file) {
    if (!file) {
      return resetPreview();
    }

    var reader = new FileReader();
    reader.onload = function (event) {
      if (previewImage) {
        previewImage.src = event.target.result;
        previewImage.alt = file.name;

        // Get image dimensions
        var img = new Image();
        img.onload = function() {
          if (uploadBox && imagePreview) {
            uploadBox.style.display = "none";
            imagePreview.style.display = "block";
          }
          showImageInfo(file, img.width, img.height);
        };
        img.onerror = function() {
          showImageInfo(file, 0, 0);
        };
        img.src = event.target.result;
      }

      if (uploadText) {
        uploadText.textContent = file.name;
      }
      if (uploadError) {
        uploadError.textContent = "";
      }
    };
    reader.readAsDataURL(file);
  }

  function validateFile(file) {
    if (!file) {
      return "";
    }
    var allowed = ["image/jpeg", "image/png", "image/webp"];
    if (!allowed.includes(file.type)) {
      return "Seuls les formats JPG, PNG et WEBP sont autorisés.";
    }
    if (file.size > MAX_FILE_SIZE) {
      return `La taille maximale autorisée est de 5 MB (votre fichier: ${(file.size / (1024 * 1024)).toFixed(2)} MB).`;
    }
    return "";
  }

  function handleFile(fileList) {
    if (!fileList || !fileList.length) {
      resetPreview();
      return;
    }
    var error = validateFile(fileList[0]);
    if (error) {
      if (uploadError) {
        uploadError.textContent = error;
      }
      resetPreview();
      return;
    }
    showPreview(fileList[0]);
  }

  function handleDrop(event) {
    event.preventDefault();
    event.stopPropagation();
    var dt = event.dataTransfer;
    if (!dt || !dt.files || !dt.files.length) return;
    uploadInput.files = dt.files;
    handleFile(dt.files);
  }

  function handleDragOver(event) {
    event.preventDefault();
    event.stopPropagation();
    event.dataTransfer.dropEffect = "copy";
  }

  if (uploadBox) {
    uploadBox.addEventListener("click", function() {
      uploadInput.click();
    });
    uploadBox.addEventListener("drop", handleDrop);
    uploadBox.addEventListener("dragover", handleDragOver);
  }

  if (uploadInput) {
    uploadInput.addEventListener("change", function () {
      handleFile(uploadInput.files);
    });
  }

  if (removeButton) {
    removeButton.addEventListener("click", function(e) {
      e.preventDefault();
      resetPreview();
    });
  }
});

  }
  var uploadBox = document.querySelector(".upload-box");
  if (uploadBox) {
    uploadBox.addEventListener("dragover", handleDragOver);
    uploadBox.addEventListener("drop", handleDrop);
    uploadBox.addEventListener("click", function () {
      if (uploadInput) {
        uploadInput.click();
      }
    });
  }
  if (removeButton) {
    removeButton.addEventListener("click", function (event) {
      event.preventDefault();
      resetPreview();
    });
  }
});